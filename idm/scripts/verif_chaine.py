#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vérification de bout en bout de la chaîne IDM « scoring de crédit bancaire ».

    python scripts/verif_chaine.py               # vérifie (aucune modification de fichier)
    python scripts/verif_chaine.py --regenerer   # recalcule XMI, modèle relationnel et src-gen puis vérifie

Étapes contrôlées : métamodèle + OCL, DSL, ATL, Acceleo, cohérence de la chaîne, compilation Java.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RACINE, "scripts", "outils"))
sys.dont_write_bytecode = True
import idm_chaine as I  # noqa: E402


def p(*parts):
    return os.path.join(RACINE, *parts)


ECORE_SRC = p("org.banque.credit.model", "model", "banqueCredit.ecore")
GENMODEL = p("org.banque.credit.model", "model", "banqueCredit.genmodel")
XTEXT = p("org.banque.creditdsl", "src", "org", "banque", "creditdsl", "CreditDsl.xtext")
CREDIT = p("org.banque.creditdsl", "modeles", "banque_test.credit")
XMI_SRC = p("org.banque.creditdsl", "modeles", "banque_test.xmi")
ECORE_REL = p("org.banque.credit.atl", "metamodels", "relationnelCredit.ecore")
ATL = p("org.banque.credit.atl", "transformations", "Credit2Relationnel.atl")
XMI_REL = p("org.banque.credit.atl", "models", "banque_relationnel.xmi")
MTL = p("org.banque.credit.acceleo", "src", "org", "banque", "credit", "acceleo", "generateCredit.mtl")
JAVA = p("org.banque.credit.java")
SRC_GEN = p(JAVA, "src-gen")

nb_ko = 0


def ok(msg):
    print("  [OK] " + msg)


def ko(msg):
    global nb_ko
    nb_ko += 1
    print("  [KO] " + msg)


def check(cond, msg):
    (ok if cond else ko)(msg)
    return cond


def titre(t):
    print("\n== " + t)


# ------------------------------------------------------------------ lecture d'un .ecore
def lire_ecore(chemin):
    r = ET.parse(chemin).getroot()
    pkg = {"nsURI": r.get("nsURI"), "nsPrefix": r.get("nsPrefix"), "name": r.get("name"), "classes": {}, "enums": {}}
    for c in r.findall("eClassifiers"):
        t = c.get(I.XSI)
        if t == "ecore:EEnum":
            pkg["enums"][c.get("name")] = [l.get("name") for l in c.findall("eLiterals")]
        elif t == "ecore:EClass":
            feats = {}
            for f in c.findall("eStructuralFeatures"):
                et = f.get("eType") or ""
                feats[f.get("name")] = dict(
                    kind="attr" if f.get(I.XSI) == "ecore:EAttribute" else "ref",
                    lower=int(f.get("lowerBound", "0")), upper=int(f.get("upperBound", "1")),
                    cible=et.split("//")[-1], containment=f.get("containment") == "true",
                    opposite=f.get("eOpposite"), transient=f.get("transient") == "true", eType=et)
            pkg["classes"][c.get("name")] = feats
    return pkg


# ------------------------------------------------------------------ 1. métamodèle
def verif_metamodele():
    titre("1. Métamodèle Ecore, genmodel et contraintes OCL")
    for f in (ECORE_SRC, GENMODEL, ECORE_REL, XMI_SRC, XMI_REL):
        try:
            ET.parse(f)
        except ET.ParseError as e:
            ko("XML mal formé : %s (%s)" % (os.path.relpath(f, RACINE), e))
            return None
    ok("fichiers .ecore / .genmodel / .xmi bien formés")
    m = lire_ecore(ECORE_SRC)
    check(m["nsURI"] == "http://enspd.cm/banquecredit" and m["nsPrefix"] == "banqueCredit",
          "nsURI = %s, nsPrefix = %s" % (m["nsURI"], m["nsPrefix"]))
    check({"AgenceCredit", "Client", "DemandeCredit"} <= set(m["classes"]), "classes AgenceCredit, Client, DemandeCredit présentes")
    ok_ref = True
    for cn, feats in m["classes"].items():
        for fn, f in feats.items():
            if f["kind"] == "attr":
                continue
            if f["cible"] not in m["classes"]:
                ko("%s.%s : type cible inconnu %s" % (cn, fn, f["cible"]))
                ok_ref = False
            if f["opposite"]:
                _, cls, feat = f["opposite"].replace("#//", "").partition("/")[0], f["opposite"].split("/")[-2], f["opposite"].split("/")[-1]
                opp = m["classes"].get(cls, {}).get(feat)
                if not opp or opp["opposite"] != "#//%s/%s" % (cn, fn) or cls != f["cible"]:
                    ko("eOpposite non symétrique : %s.%s" % (cn, fn))
                    ok_ref = False
                if f["containment"] and (opp["upper"] != 1 or opp["lower"] != 1 or opp["containment"]):
                    ko("%s.%s : l'opposé d'un containment doit être 1..1 non contenant" % (cn, fn))
                    ok_ref = False
    check(ok_ref, "références : types cibles, eOpposite symétriques, containment cohérent")
    c = m["classes"]
    check(c["AgenceCredit"]["clients"]["containment"] and c["AgenceCredit"]["demandes"]["containment"]
          and c["AgenceCredit"]["clients"]["upper"] == -1, "agence contient clients et demandes (0..*)")
    check(c["DemandeCredit"]["client"]["lower"] == 1 and c["DemandeCredit"]["client"]["upper"] == 1,
          "DemandeCredit.client : multiplicité 1..1")
    check(c["Client"]["demandes"]["upper"] == -1 and c["Client"]["demandes"]["opposite"] == "#//DemandeCredit/client",
          "Client.demandes 0..* opposée à DemandeCredit.client")
    check(m["enums"].get("TypeCredit") == ["CONSOMMATION", "IMMOBILIER", "AUTO"], "énumération TypeCredit")
    # genmodel
    g = I.lire(GENMODEL)
    manque = [cn for cn in m["classes"] if "banqueCredit.ecore#//%s\"" % cn not in g]
    manque += ["%s.%s" % (cn, fn) for cn, fs in m["classes"].items() for fn in fs
               if "banqueCredit.ecore#//%s/%s\"" % (cn, fn) not in g]
    check(not manque, "genmodel couvre toutes les classes et propriétés" + (" (manque %s)" % manque if manque else ""))
    # OCL
    cs, pb = I.contraintes_ocl(ECORE_SRC)
    check(not pb, "annotations 'constraints' alignées avec les corps OCL" + (" : %s" % pb if pb else ""))
    total = sum(len(v) for v in cs.values())
    check(total >= 3, "%d contraintes OCL déclarées (>= 3) : %s" % (
        total, ", ".join("%s.%s" % (k, n) for k, v in cs.items() for n in v)))
    try:
        for v in cs.values():
            for t in v.values():
                I.Ocl(t)
        ok("toutes les contraintes OCL sont syntaxiquement valides")
    except SyntaxError as e:
        ko(str(e))
        return m, cs
    ag = I.charger_xmi_source(XMI_SRC)
    viol = I.valider_ocl(ag, cs)
    check(not viol, "modèle banque_test.xmi : aucune violation OCL" + (" : %s" % viol if viol else ""))
    # tests négatifs : chaque famille de contrainte doit détecter une violation
    def mutant(modif):
        a = I.charger_xmi_source(XMI_SRC)
        modif(a)
        return {v.split(" ")[0] for v in I.valider_ocl(a, cs)}
    tests = {
        "Client.revenuPositif": lambda a: setattr(a.clients[0], "revenuMensuel", -5),
        "Client.chargesCoherentes": lambda a: setattr(a.clients[0], "chargesMensuelles", a.clients[0].revenuMensuel),
        "Client.ageValide": lambda a: setattr(a.clients[0], "age", 12),
        "DemandeCredit.demandeValide": lambda a: setattr(a.demandes[0], "dureeMois", 999),
        "AgenceCredit.clientsUniques": lambda a: setattr(a.clients[1], "identifiant", a.clients[0].identifiant),
        "DemandeCredit.clientMemeAgence": lambda a: setattr(a.demandes[0].client, "agence", I.Obj("AgenceCredit")),
    }
    for nom, f in tests.items():
        check(nom in mutant(f), "test négatif : %s détecte un modèle invalide" % nom)
    return m, cs


# ------------------------------------------------------------------ conformité XMI -> ecore
def conforme(xmi, ecore, nom):
    pkg = lire_ecore(ecore)
    racine = ET.parse(xmi).getroot()
    pb = []

    def visite(e, classe):
        feats = pkg["classes"][classe]
        for a, v in e.attrib.items():
            if a.startswith("{") or a.startswith("xmlns"):
                continue
            if a not in feats:
                pb.append("%s : attribut inconnu '%s'" % (classe, a))
            elif feats[a]["kind"] == "attr" and feats[a]["cible"] in pkg["enums"] and v not in pkg["enums"][feats[a]["cible"]]:
                pb.append("%s.%s : littéral %s invalide" % (classe, a, v))
        for fn, f in feats.items():
            if f["kind"] == "attr" and f["lower"] >= 1 and fn not in e.attrib:
                pb.append("%s.%s obligatoire (1..1) absent" % (classe, fn))
            if f["kind"] == "ref" and not f["containment"] and f["lower"] >= 1 and not f["opposite"] and fn not in e.attrib:
                pb.append("%s.%s obligatoire absent" % (classe, fn))
        for ch in e:
            if ch.tag not in feats or not feats[ch.tag]["containment"]:
                pb.append("%s : enfant '%s' non contenu dans le métamodèle" % (classe, ch.tag))
            else:
                visite(ch, feats[ch.tag]["cible"])

    visite(racine, racine.tag.split("}")[1])
    check(not pb, "%s conforme à son métamodèle%s" % (nom, " : " + "; ".join(pb[:4]) if pb else ""))


# ------------------------------------------------------------------ 2. DSL
def verif_dsl(m, regen):
    titre("2. DSL Xtext et modèle banque_test.credit")
    g = I.lire(XTEXT)
    check(g.startswith("grammar org.banque.creditdsl.CreditDsl") and 'import "http://enspd.cm/banquecredit"' in g,
          "grammaire importe le métamodèle banqueCredit (nsURI correct)")
    regles = re.findall(r"^(\w+)(?: returns [\w:]+)?:\n?(.*?);\s*$", g, re.S | re.M)
    erreurs = []
    for nom, corps in re.findall(r"^(\w+):\s*\n(.*?);", g, re.S | re.M):
        if nom in m["classes"]:
            for feat in re.findall(r"(\w+)\s*\+?=", corps):
                if feat not in m["classes"][nom]:
                    erreurs.append("%s.%s absent du métamodèle" % (nom, feat))
            for feat, f in m["classes"][nom].items():
                if f["lower"] >= 1 and not f["opposite"] and not re.search(r"\b%s\s*\+?=" % feat, corps):
                    erreurs.append("%s.%s (1..1) non alimenté par la grammaire" % (nom, feat))
    check(not erreurs, "grammaire fidèle au métamodèle (features, attributs obligatoires)" + (" : %s" % erreurs if erreurs else ""))
    check(all(("%s=" % x) in g or x in g for x in ("clients+=Client", "demandes+=DemandeCredit", "client=[Client | ID]")),
          "containments et référence croisée client=[Client|ID] déclarés")
    try:
        ag = I.analyser_dsl(I.lire(CREDIT))
        ok("banque_test.credit analysé : %d clients, %d demandes" % (len(ag.clients), len(ag.demandes)))
    except I.ErreurDsl as e:
        ko("DSL : %s" % e)
        return None
    types = {d.typeCredit for d in ag.demandes}
    check(types == {"CONSOMMATION", "IMMOBILIER", "AUTO"}, "l'exemple couvre les 3 types de crédit")
    for texte, msg in (('agence A "x" { demande D1 pour Z { type auto montant 1 duree 1 taux 1.0 } }', "client inconnu"),
                       ('agence A "x" { client C "n" { age 3.5 revenu 1 charges 1 incidents 0 } }', "entier attendu")):
        try:
            I.analyser_dsl(texte)
            ko("test négatif DSL non détecté : " + msg)
        except I.ErreurDsl:
            ok("test négatif DSL : %s rejeté" % msg)
    xmi = I.ecrire_xmi_source(ag)
    if regen:
        I.ecrire(XMI_SRC, xmi)
    check(I.lire(XMI_SRC) == xmi, "banque_test.xmi == conversion de banque_test.credit")
    conforme(XMI_SRC, ECORE_SRC, "banque_test.xmi")
    return ag


# ------------------------------------------------------------------ 3. ATL
def verif_atl(regen):
    titre("3. Transformation ATL et modèle relationnel")
    a = I.lire(ATL)
    helpers = re.findall(r"^helper context \S+ def : (\w+)", a, re.M)
    regles = re.findall(r"^rule (\w+)", a, re.M)
    check(len(helpers) >= 1, "%d helpers : %s" % (len(helpers), ", ".join(helpers)))
    check({"Agence2Schema", "Client2Ligne", "Demande2Ligne"} <= set(regles), "règles : " + ", ".join(regles))
    check(a.count("(") == a.count(")") and a.count("{") == a.count("}"), "parenthèses et accolades équilibrées")
    check("module Credit2Relationnel;" in a and "create OUT : relationnelCredit from IN : banqueCredit;" in a, "en-tête du module ATL")
    miroir = {"numero", "ratioEndettement", "scoreCredit", "mensualite", "tauxEffort", "decision"}
    check(miroir <= set(helpers), "les helpers de scoring du miroir de contrôle existent dans l'ATL")
    ag = I.charger_xmi_source(XMI_SRC)
    xmi = I.ecrire_xmi_relationnel(I.atl_transformer(ag))
    if regen:
        I.ecrire(XMI_REL, xmi)
    check(I.lire(XMI_REL) == xmi, "banque_relationnel.xmi == résultat des règles ATL appliquées à banque_test.xmi")
    conforme(XMI_REL, ECORE_REL, "banque_relationnel.xmi")
    s = I.charger_xmi_relationnel(XMI_REL)
    bonnes = all(len(l) == len(t.colonnes) for t in s.tables for l in t.lignes)
    check(bonnes, "chaque ligne a une cellule par colonne")
    ids = {t.nom: {l[0].valeur for l in t.lignes} for t in s.tables}
    fk_ok = all(l[2].valeur in ids["CLIENT"] for l in s.tables[1].lignes)
    check(fk_ok, "clés étrangères DEMANDE.clientId -> CLIENT.id toutes résolues")
    check(len(s.tables[0].lignes) == len(ag.clients) and len(s.tables[1].lignes) == len(ag.demandes),
          "une ligne par client (%d) et par demande (%d)" % (len(ag.clients), len(ag.demandes)))
    decs = {l[9].valeur for l in s.tables[1].lignes}
    check(decs <= {"ACCEPTEE", "A_ETUDIER", "REFUSEE"} and len(decs) >= 2, "décisions produites : %s" % sorted(decs))
    return s


# ------------------------------------------------------------------ 4. Acceleo
def verif_acceleo(regen):
    titre("4. Générateur Acceleo, zones protégées, séparation généré/manuel")
    t = I.lire(MTL)
    check("[module generateCredit('http://enspd.cm/relationnelcredit')]" in t and "[comment @main /]" in t,
          "module Acceleo et template principal (@main)")
    check(t.count("[template") == t.count("[/template]") and t.count("[file") == t.count("[/file]")
          and t.count("[for") == t.count("[/for]") and t.count("[if") == t.count("[/if]"),
          "balises Acceleo équilibrées (template, file, for, if)")
    check("[protected ('methodes')]" in t and "[/protected]" in t, "zone protégée 'methodes' déclarée dans le template")
    s = I.charger_xmi_relationnel(XMI_REL)
    sortie = I.acceleo_generer(s, SRC_GEN)
    if regen:
        for k, v in sortie.items():
            I.ecrire(os.path.join(SRC_GEN, k), v)
    diff = [k for k, v in sortie.items() if not os.path.exists(os.path.join(SRC_GEN, k)) or I.lire(os.path.join(SRC_GEN, k)) != v]
    check(not diff, "src-gen/ == sortie du générateur appliqué à banque_relationnel.xmi" + (" (écarts : %s)" % diff if diff else ""))
    # test des zones protégées sur copie temporaire
    tmp = tempfile.mkdtemp()
    try:
        d = os.path.join(tmp, "src-gen")
        shutil.copytree(SRC_GEN, d)
        f = os.path.join(d, "banque", "credit", "generated", "Demande.java")
        txt = I.lire(f).replace("// Ajouter ici les méthodes manuelles (zone protégée).",
                                "public int signature() { return 42; } // CODE-MANUEL-TEST")
        I.ecrire(f, txt)
        for k, v in I.acceleo_generer(s, d).items():
            I.ecrire(os.path.join(d, k), v)
        check("CODE-MANUEL-TEST" in I.lire(f), "zone protégée : le code manuel survit à la régénération")
        # idempotence
        avant = {k: I.lire(os.path.join(d, k)) for k in sortie}
        for k, v in I.acceleo_generer(s, d).items():
            I.ecrire(os.path.join(d, k), v)
        check(all(I.lire(os.path.join(d, k)) == v for k, v in avant.items()), "régénération idempotente")
        # zone existante du dépôt (Client.estProfilSur)
        check("estProfilSur" in I.lire(os.path.join(SRC_GEN, "banque/credit/generated/Client.java")),
              "la zone protégée de Client contient bien la méthode manuelle estProfilSur()")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    manuel = os.path.join(JAVA, "src", "banque", "credit", "manuel", "SimulateurManuel.java")
    check(os.path.exists(manuel) and "banque.credit.generated" in I.lire(manuel), "code manuel séparé (src/) et appuyé sur le code généré (src-gen/)")
    gens = [os.path.join(dp, f) for dp, _, fs in os.walk(SRC_GEN) for f in fs if f.endswith(".java")]
    check(all("package banque.credit.generated;" in I.lire(x) for x in gens) and not any("manuel" in x for x in gens),
          "src-gen/ ne contient que le package banque.credit.generated")


# ------------------------------------------------------------------ 5. Java
def verif_java():
    titre("5. Compilation Java (-Xlint:all -Werror) et simulation")
    javac, java = shutil.which("javac"), shutil.which("java")
    if not javac or not java:
        ko("JDK introuvable (javac/java) : installer un JDK 11+ et l'ajouter au PATH")
        return
    sources = [os.path.join(dp, f) for base in ("src-gen", "src") for dp, _, fs in os.walk(os.path.join(JAVA, base))
               for f in fs if f.endswith(".java")]
    out = tempfile.mkdtemp()
    try:
        r = subprocess.run([javac, "-Xlint:all", "-Werror", "-encoding", "UTF-8", "-d", out] + sources,
                           capture_output=True, text=True)
        msg = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "JAVA_TOOL_OPTIONS" not in l)
        check(r.returncode == 0 and not msg.strip(), "javac sans erreur ni avertissement (%d fichiers)" % len(sources)
              + ("\n" + msg if msg.strip() else ""))
        if r.returncode == 0:
            r = subprocess.run([java, "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-cp", out,
                                "banque.credit.manuel.SimulateurManuel"], capture_output=True, text=True, encoding="utf-8")
            check(r.returncode == 0 and "Contrôle de cohérence modèle/code : OK" in r.stdout,
                  "simulation : recalcul indépendant == scoring ATL (8 demandes)")
    finally:
        shutil.rmtree(out, ignore_errors=True)


# ------------------------------------------------------------------ 6. propreté
def verif_proprete():
    titre("6. Propreté de l'arborescence")
    indesirables = []
    for dp, dn, fs in os.walk(RACINE):
        for x in dn:
            if x in ("__pycache__", "bin", ".git"):
                indesirables.append(os.path.relpath(os.path.join(dp, x), RACINE))
        for f in fs:
            if f.endswith((".pyc", ".class", ".tmp", ".bak", "~")):
                indesirables.append(os.path.relpath(os.path.join(dp, f), RACINE))
    check(not indesirables, "aucun fichier temporaire" + (" : %s" % indesirables if indesirables else ""))


def main():
    regen = "--regenerer" in sys.argv
    print("Chaîne IDM - scoring de crédit bancaire" + (" (mode --regenerer)" if regen else ""))
    r = verif_metamodele()
    if r:
        verif_dsl(r[0], regen)
        verif_atl(regen)
        verif_acceleo(regen)
        verif_java()
        verif_proprete()
    print("\n" + ("RÉSULTAT : TOUT EST COHÉRENT (0 anomalie)" if nb_ko == 0 else "RÉSULTAT : %d anomalie(s)" % nb_ko))
    sys.exit(1 if nb_ko else 0)


if __name__ == "__main__":
    main()
