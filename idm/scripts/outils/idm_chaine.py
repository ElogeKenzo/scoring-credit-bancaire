# -*- coding: utf-8 -*-
"""Outillage de contrôle de la chaîne IDM « scoring de crédit ».

Ce module reproduit, de façon indépendante d'Eclipse, la sémantique des quatre étapes
(DSL Xtext -> XMI -> ATL -> Acceleo) afin de pouvoir vérifier la cohérence de la chaîne
en ligne de commande. Les règles codées ici sont le miroir exact de :
  - CreditDsl.xtext                (analyse syntaxique du DSL)
  - Credit2Relationnel.atl         (helpers et règles)
  - generateCredit.mtl             (templates et zones protégées)
"""
import math
import os
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

NS_SRC = "http://enspd.cm/banquecredit"
NS_REL = "http://enspd.cm/relationnelcredit"
XMI = "{http://www.omg.org/XMI}"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"
TYPES_CREDIT = {"consommation": "CONSOMMATION", "immobilier": "IMMOBILIER", "auto": "AUTO"}


def lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write(texte)


class Obj:
    """Objet de modèle minimal (attributs accessibles par nom)."""

    def __init__(self, classe, **kw):
        self.__dict__["classe"] = classe
        self.__dict__.update(kw)


# --------------------------------------------------------------------------- DSL
KEYWORDS = {"agence", "client", "demande", "pour", "age", "revenu", "charges", "incidents",
            "type", "montant", "duree", "taux", "consommation", "immobilier", "auto"}
TOKEN_RE = re.compile(r'\s+|//[^\n]*|/\*.*?\*/|(?P<STRING>"[^"\n]*")|(?P<NUM>\d+(?:\.\d+)?)'
                      r'|(?P<ID>[A-Za-z_]\w*)|(?P<SYM>[{}])', re.S)


class ErreurDsl(Exception):
    pass


def tokeniser(texte):
    pos, jetons = 0, []
    while pos < len(texte):
        m = TOKEN_RE.match(texte, pos)
        if not m:
            ligne = texte.count("\n", 0, pos) + 1
            raise ErreurDsl("caractère inattendu ligne %d : %r" % (ligne, texte[pos]))
        pos = m.end()
        for k in ("STRING", "NUM", "ID", "SYM"):
            if m.group(k) is not None:
                jetons.append((k, m.group(k), texte.count("\n", 0, m.start()) + 1))
    return jetons


class Analyseur:
    """Analyseur descendant récursif de la grammaire CreditDsl.xtext."""

    def __init__(self, jetons):
        self.j, self.i = jetons, 0

    def _suivant(self):
        if self.i >= len(self.j):
            raise ErreurDsl("fin de fichier inattendue")
        t = self.j[self.i]
        self.i += 1
        return t

    def _mot(self, mot):
        t = self._suivant()
        if t[1] != mot:
            raise ErreurDsl("ligne %d : '%s' attendu, '%s' trouvé" % (t[2], mot, t[1]))

    def _id(self):
        t = self._suivant()
        if t[0] != "ID" or t[1] in KEYWORDS:
            raise ErreurDsl("ligne %d : identifiant attendu, '%s' trouvé" % (t[2], t[1]))
        return t[1]

    def _chaine(self):
        t = self._suivant()
        if t[0] != "STRING":
            raise ErreurDsl("ligne %d : chaîne attendue, '%s' trouvé" % (t[2], t[1]))
        return t[1][1:-1]

    def _int(self):
        t = self._suivant()
        if t[0] != "NUM" or "." in t[1]:
            raise ErreurDsl("ligne %d : entier attendu, '%s' trouvé" % (t[2], t[1]))
        return int(t[1])

    def _decimal(self):
        t = self._suivant()
        if t[0] != "NUM":
            raise ErreurDsl("ligne %d : décimal attendu, '%s' trouvé" % (t[2], t[1]))
        return float(t[1])

    def agence(self):
        self._mot("agence")
        ag = Obj("AgenceCredit", code=self._id(), nom=self._chaine(), clients=[], demandes=[])
        self._mot("{")
        refs = []
        while self.j[self.i][1] != "}":
            t = self.j[self.i][1]
            if t == "client":
                ag.clients.append(self.client(ag))
            elif t == "demande":
                d, ref = self.demande(ag)
                ag.demandes.append(d)
                refs.append((d, ref, self.j[self.i - 1][2]))
            else:
                raise ErreurDsl("ligne %d : 'client' ou 'demande' attendu" % self.j[self.i][2])
        self._mot("}")
        if self.i != len(self.j):
            raise ErreurDsl("texte après la fin de l'agence")
        index = {c.identifiant: c for c in ag.clients}
        for d, ref, ligne in refs:  # résolution des références croisées [Client|ID]
            if ref not in index:
                raise ErreurDsl("ligne %d : client '%s' inconnu" % (ligne, ref))
            d.client = index[ref]
            index[ref].demandes.append(d)
        return ag

    def client(self, ag):
        self._mot("client")
        c = Obj("Client", agence=ag, demandes=[], identifiant=self._id(), nom=self._chaine())
        self._mot("{")
        for mot, champ in (("age", "age"), ("revenu", "revenuMensuel"),
                           ("charges", "chargesMensuelles"), ("incidents", "incidentsPaiement")):
            self._mot(mot)
            setattr(c, champ, self._int())
        self._mot("}")
        return c

    def demande(self, ag):
        self._mot("demande")
        d = Obj("DemandeCredit", agence=ag, reference=self._id())
        self._mot("pour")
        ref = self._id()
        self._mot("{")
        self._mot("type")
        t = self._suivant()
        if t[1] not in TYPES_CREDIT:
            raise ErreurDsl("ligne %d : type de crédit inconnu '%s'" % (t[2], t[1]))
        d.typeCredit = TYPES_CREDIT[t[1]]
        self._mot("montant")
        d.montant = self._int()
        self._mot("duree")
        d.dureeMois = self._int()
        self._mot("taux")
        d.tauxAnnuel = self._decimal()
        self._mot("}")
        return d, ref


def analyser_dsl(texte):
    return Analyseur(tokeniser(texte)).agence()


def ecrire_xmi_source(ag):
    idx = {id(c): i for i, c in enumerate(ag.clients)}
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<banqueCredit:AgenceCredit xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
         'xmlns:banqueCredit="%s" code=%s nom=%s>' % (NS_SRC, quoteattr(ag.code), quoteattr(ag.nom))]
    for c in ag.clients:
        L.append('  <clients identifiant=%s nom=%s age="%d" revenuMensuel="%d" chargesMensuelles="%d" '
                 'incidentsPaiement="%d"/>' % (quoteattr(c.identifiant), quoteattr(c.nom), c.age,
                                               c.revenuMensuel, c.chargesMensuelles, c.incidentsPaiement))
    for d in ag.demandes:
        L.append('  <demandes reference=%s client="//@clients.%d" typeCredit="%s" montant="%d" '
                 'dureeMois="%d" tauxAnnuel="%r"/>' % (quoteattr(d.reference), idx[id(d.client)],
                                                       d.typeCredit, d.montant, d.dureeMois, d.tauxAnnuel))
    L.append('</banqueCredit:AgenceCredit>')
    return "\n".join(L) + "\n"


def charger_xmi_source(chemin):
    r = ET.parse(chemin).getroot()
    if r.tag != "{%s}AgenceCredit" % NS_SRC:
        raise ValueError("racine inattendue : " + r.tag)
    ag = Obj("AgenceCredit", code=r.get("code"), nom=r.get("nom"), clients=[], demandes=[])
    for e in r.findall("clients"):
        ag.clients.append(Obj("Client", agence=ag, demandes=[], identifiant=e.get("identifiant"),
                              nom=e.get("nom"), age=int(e.get("age")), revenuMensuel=int(e.get("revenuMensuel")),
                              chargesMensuelles=int(e.get("chargesMensuelles")),
                              incidentsPaiement=int(e.get("incidentsPaiement"))))
    for e in r.findall("demandes"):
        m = re.fullmatch(r"//@clients\.(\d+)", e.get("client"))
        c = ag.clients[int(m.group(1))]
        d = Obj("DemandeCredit", agence=ag, client=c, reference=e.get("reference"),
                typeCredit=e.get("typeCredit", "CONSOMMATION"), montant=int(e.get("montant")),
                dureeMois=int(e.get("dureeMois")), tauxAnnuel=float(e.get("tauxAnnuel")))
        ag.demandes.append(d)
        c.demandes.append(d)
    return ag


# --------------------------------------------------------------------------- OCL
class Ocl:
    """Évaluateur du sous-ensemble d'OCL utilisé dans banqueCredit.ecore."""
    TOK = re.compile(r"\s*(?:(?P<N>\d+(?:\.\d+)?)|(?P<I>[A-Za-z_]\w*)|(?P<O>->|>=|<=|<>|[().<>=+\-*/,]))")

    def __init__(self, source):
        self.t, pos = [], 0
        source = source.strip()
        while pos < len(source):
            m = self.TOK.match(source, pos)
            if not m:
                raise SyntaxError("OCL : caractère illégal en %d dans %r" % (pos, source))
            pos = m.end()
            k = "N" if m.group("N") else ("I" if m.group("I") else "O")
            self.t.append((k, m.group(k)))
        self.p = 0
        self.ast = self._ou()
        if self.p != len(self.t):
            raise SyntaxError("OCL : jeton inattendu %r dans %r" % (self.t[self.p][1], source))

    def _pk(self):
        return self.t[self.p] if self.p < len(self.t) else (None, None)

    def _prend(self, v=None):
        k, x = self._pk()
        if k is None or (v is not None and x != v):
            raise SyntaxError("OCL : %r attendu" % v)
        self.p += 1
        return x

    def _ou(self):
        g = self._et()
        while self._pk()[1] == "or":
            self._prend()
            g = ("or", g, self._et())
        return g

    def _et(self):
        g = self._rel()
        while self._pk()[1] == "and":
            self._prend()
            g = ("and", g, self._rel())
        return g

    def _rel(self):
        g = self._add()
        if self._pk()[1] in ("=", "<>", "<", "<=", ">", ">="):
            op = self._prend()
            g = (op, g, self._add())
        return g

    def _add(self):
        g = self._mul()
        while self._pk()[1] in ("+", "-"):
            op = self._prend()
            g = (op, g, self._mul())
        return g

    def _mul(self):
        g = self._un()
        while self._pk()[1] in ("*", "/"):
            op = self._prend()
            g = (op, g, self._un())
        return g

    def _un(self):
        if self._pk()[1] == "not":
            self._prend()
            return ("not", self._un())
        return self._post(self._prim())

    def _prim(self):
        k, x = self._pk()
        if k == "N":
            self._prend()
            return ("lit", float(x) if "." in x else int(x))
        if x == "(":
            self._prend()
            g = self._ou()
            self._prend(")")
            return g
        if k == "I":
            self._prend()
            return ("self",) if x == "self" else ("nav", ("self",), x)
        raise SyntaxError("OCL : expression attendue")

    def _post(self, g):
        while self._pk()[1] in (".", "->"):
            op = self._prend()
            nom = self._prend()
            if self._pk()[1] == "(":
                self._prend("(")
                arg = None
                if self._pk()[1] != ")":
                    arg = self._ou()
                self._prend(")")
                g = ("op", g, nom, arg)
            else:
                g = ("nav", g, nom)
        return g

    def evaluer(self, obj):
        return self._ev(self.ast, obj, obj)

    def _ev(self, a, s, it):
        k = a[0]
        if k == "lit":
            return a[1]
        if k == "self":
            return s
        if k == "nav":
            base = it if a[1] == ("self",) and it is not s else self._ev(a[1], s, it)
            return getattr(base, a[2])
        if k == "op":
            coll = self._ev(a[1], s, it)
            if a[2] == "size":
                return len(coll)
            if a[2] == "notEmpty":
                return len(coll) > 0
            if a[2] == "isEmpty":
                return len(coll) == 0
            if a[2] == "isUnique":
                vals = [self._ev(a[3], s, e) for e in coll]
                return len(vals) == len(set(vals))
            raise SyntaxError("opération OCL non supportée : " + a[2])
        if k == "not":
            return not self._ev(a[1], s, it)
        if k in ("and", "or"):
            g, d = self._ev(a[1], s, it), self._ev(a[2], s, it)
            return (g and d) if k == "and" else (g or d)
        g, d = self._ev(a[1], s, it), self._ev(a[2], s, it)
        return {"=": lambda: g == d, "<>": lambda: g != d, "<": lambda: g < d, "<=": lambda: g <= d,
                ">": lambda: g > d, ">=": lambda: g >= d, "+": lambda: g + d, "-": lambda: g - d,
                "*": lambda: g * d, "/": lambda: g / d}[k]()


def contraintes_ocl(chemin_ecore):
    """{classe: {nom_contrainte: texte_ocl}} + liste de problèmes de cohérence d'annotations."""
    r = ET.parse(chemin_ecore).getroot()
    res, pb = {}, []
    for c in r.findall("eClassifiers"):
        if c.get(XSI) != "ecore:EClass":
            continue
        noms, corps = [], {}
        for a in c.findall("eAnnotations"):
            if a.get("source") == "http://www.eclipse.org/emf/2002/Ecore":
                for d in a.findall("details"):
                    if d.get("key") == "constraints":
                        noms = d.get("value").split()
            elif a.get("source") == "http://www.eclipse.org/emf/2002/Ecore/OCL/Pivot":
                corps = {d.get("key"): d.get("value") for d in a.findall("details")}
        if set(noms) != set(corps):
            pb.append("%s : liste 'constraints' %s != corps OCL %s" % (c.get("name"), sorted(noms), sorted(corps)))
        if corps:
            res[c.get("name")] = corps
    return res, pb


def valider_ocl(ag, contraintes):
    """Retourne la liste des violations (chaînes) sur le modèle ag."""
    viol = []
    cibles = {"AgenceCredit": [ag], "Client": ag.clients, "DemandeCredit": ag.demandes}
    for classe, cs in contraintes.items():
        for nom, texte in cs.items():
            ocl = Ocl(texte)
            for o in cibles[classe]:
                if not ocl.evaluer(o):
                    viol.append("%s.%s violée sur %s" % (classe, nom, getattr(o, "identifiant", None)
                                                         or getattr(o, "reference", None) or o.code))
    return viol


# --------------------------------------------------------------------------- ATL (miroir)
def arrondi(x):
    return int(math.floor(x + 0.5))


def h_ratio(c):                       # helper Client.ratioEndettement
    return arrondi(100 * c.chargesMensuelles / c.revenuMensuel)


def h_score(c):                       # helper Client.scoreCredit
    return max(0, 100 - h_ratio(c) - 10 * c.incidentsPaiement)


def h_mensualite(d):                  # helper DemandeCredit.mensualite
    r = d.tauxAnnuel / 1200
    if r == 0:
        return arrondi(d.montant / d.dureeMois)
    f = 1.0
    for _ in range(d.dureeMois):
        f = f * (1 + r)
    return arrondi(d.montant * r * f / (f - 1))


def h_taux_effort(d):                 # helper DemandeCredit.tauxEffort
    return arrondi(100 * (d.client.chargesMensuelles + h_mensualite(d)) / d.client.revenuMensuel)


def h_decision(d):                    # helper DemandeCredit.decision
    s = h_score(d.client)
    if s >= 60 and h_taux_effort(d) <= 40:
        return "ACCEPTEE"
    return "A_ETUDIER" if s >= 40 else "REFUSEE"


COLS_CLIENT = [("id", "INTEGER", True, None), ("identifiant", "VARCHAR", False, None),
               ("nom", "VARCHAR", False, None), ("age", "INTEGER", False, None),
               ("revenu", "INTEGER", False, None), ("charges", "INTEGER", False, None),
               ("incidents", "INTEGER", False, None), ("ratioEndettement", "INTEGER", False, None),
               ("score", "INTEGER", False, None)]
COLS_DEMANDE = [("id", "INTEGER", True, None), ("reference", "VARCHAR", False, None),
                ("clientId", "INTEGER", False, 0), ("typeCredit", "VARCHAR", False, None),
                ("montant", "INTEGER", False, None), ("duree", "INTEGER", False, None),
                ("taux", "REAL", False, None), ("mensualite", "INTEGER", False, None),
                ("tauxEffort", "INTEGER", False, None), ("decision", "VARCHAR", False, None)]


def atl_transformer(ag):
    """Miroir de Credit2Relationnel.atl : AgenceCredit -> Schema (tables, colonnes, lignes)."""
    nums_c = {id(c): i + 1 for i, c in enumerate(ag.clients)}
    lc = [[str(i + 1), c.identifiant, c.nom, str(c.age), str(c.revenuMensuel), str(c.chargesMensuelles),
           str(c.incidentsPaiement), str(h_ratio(c)), str(h_score(c))] for i, c in enumerate(ag.clients)]
    ld = [[str(i + 1), d.reference, str(nums_c[id(d.client)]), d.typeCredit, str(d.montant),
           str(d.dureeMois), repr(d.tauxAnnuel), str(h_mensualite(d)), str(h_taux_effort(d)),
           h_decision(d)] for i, d in enumerate(ag.demandes)]
    return {"nom": ag.nom, "tables": [("CLIENT", COLS_CLIENT, lc), ("DEMANDE", COLS_DEMANDE, ld)]}


def ecrire_xmi_relationnel(sch):
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<relationnelCredit:Schema xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
         'xmlns:relationnelCredit="%s" nom=%s>' % (NS_REL, quoteattr(sch["nom"]))]
    for ti, (tn, cols, lignes) in enumerate(sch["tables"]):
        L.append('  <tables nom=%s>' % quoteattr(tn))
        for (cn, ty, pk, cible) in cols:
            L.append('    <colonnes nom=%s typeSql="%s"%s%s/>' % (
                quoteattr(cn), ty, ' clePrimaire="true"' if pk else "",
                ' cible="//@tables.%d"' % cible if cible is not None else ""))
        for ligne in lignes:
            L.append("    <lignes>")
            for ci, v in enumerate(ligne):
                L.append('      <cellules valeur=%s colonne="//@tables.%d/@colonnes.%d"/>' % (quoteattr(v), ti, ci))
            L.append("    </lignes>")
        L.append("  </tables>")
    L.append("</relationnelCredit:Schema>")
    return "\n".join(L) + "\n"


def charger_xmi_relationnel(chemin):
    r = ET.parse(chemin).getroot()
    if r.tag != "{%s}Schema" % NS_REL:
        raise ValueError("racine inattendue : " + r.tag)
    tables = []
    for t in r.findall("tables"):
        cols = [Obj("Column", nom=c.get("nom"), typeSql=c.get("typeSql", "INTEGER"),
                    clePrimaire=c.get("clePrimaire") == "true", cible=c.get("cible")) for c in t.findall("colonnes")]
        lignes = []
        for l in t.findall("lignes"):
            cel = []
            for c in l.findall("cellules"):
                m = re.fullmatch(r"//@tables\.(\d+)/@colonnes\.(\d+)", c.get("colonne"))
                cel.append(Obj("Cellule", valeur=c.get("valeur"), colonne=tables_col(tables, t, r, m)))
            lignes.append(cel)
        tables.append(Obj("Table", nom=t.get("nom"), colonnes=cols, lignes=lignes))
    # résolution des cibles de clés étrangères
    for t in tables:
        for c in t.colonnes:
            if c.cible:
                c.cible = tables[int(re.fullmatch(r"//@tables\.(\d+)", c.cible).group(1))]
    return Obj("Schema", nom=r.get("nom"), tables=tables)


def tables_col(tables, t_xml, racine, m):
    """Retourne (index table, index colonne) validé contre le XML."""
    ti, ci = int(m.group(1)), int(m.group(2))
    nb = len(racine.findall("tables")[ti].findall("colonnes"))
    if ci >= nb:
        raise ValueError("colonne hors limites : " + m.group(0))
    return (ti, ci)


# --------------------------------------------------------------------------- Acceleo (miroir)
ZONE_RE = re.compile(r"// Start of user code (\w+)\n(.*?)// End of user code", re.S)
TYPE_JAVA = {"INTEGER": "int", "REAL": "double", "VARCHAR": "String"}
TYPE_SQL = {"INTEGER": "INTEGER", "REAL": "REAL", "VARCHAR": "VARCHAR(100)"}


def nom_classe(t):
    return t.nom.lower().capitalize()


def maj1(s):
    return s[0].upper() + s[1:]


def java_str(v):
    return v.replace("\\", "\\\\").replace('"', '\\"')


def gen_entite(t, anciennes):
    nc = nom_classe(t)
    # contenu de la zone protégée : repris tel quel s'il existe déjà, sinon valeur par défaut du template
    zone = anciennes.get(("methodes",), "    // Ajouter ici les méthodes manuelles (zone protégée).\n    ")
    L = ["package banque.credit.generated;", "", "/**",
         " * Classe générée par Acceleo (generateCredit.mtl) depuis la table %s." % t.nom,
         " * Ne pas modifier en dehors de la zone protégée.", " */",
         "public final class %s {" % nc]
    for c in t.colonnes:
        L.append("    private final %s %s;" % (TYPE_JAVA[c.typeSql], c.nom))
    L.append("")
    L.append("    public %s(%s) {" % (nc, ", ".join("%s %s" % (TYPE_JAVA[c.typeSql], c.nom) for c in t.colonnes)))
    for c in t.colonnes:
        L.append("        this.%s = %s;" % (c.nom, c.nom))
    L.append("    }")
    for c in t.colonnes:
        L += ["", "    public %s get%s() {" % (TYPE_JAVA[c.typeSql], maj1(c.nom)), "        return %s;" % c.nom, "    }"]
    L += ["", "    @Override", "    public String toString() {",
          '        return "%s{" + %s + "}";' % (nc, ' + ", " + '.join('"%s=" + %s' % (c.nom, c.nom) for c in t.colonnes)),
          "    }", ""]
    return "\n".join(L) + "\n    // Start of user code methodes\n" + zone + "// End of user code\n}\n"


def valeur_java(cel, col):
    v = cel.valeur
    return '"%s"' % java_str(v) if col.typeSql == "VARCHAR" else v


def gen_donnees(s):
    L = ["package banque.credit.generated;", "", "import java.util.ArrayList;", "import java.util.Collections;",
         "import java.util.List;", "", "/**", " * Données du modèle relationnel (banque_relationnel.xmi), générées par Acceleo.",
         " */", "public final class BanqueDonnees {", '    public static final String SCHEMA = "%s";' % java_str(s.nom)]
    for t in s.tables:
        L.append("    private static final List<%s> %sS = new ArrayList<>();" % (nom_classe(t), t.nom))
    L += ["", "    static {"]
    for t in s.tables:
        for lg in t.lignes:
            L.append("        %sS.add(new %s(%s));" % (t.nom, nom_classe(t), ", ".join(
                valeur_java(c, t.colonnes[c.colonne[1]]) for c in lg)))
    L += ["    }", "", "    private BanqueDonnees() {", "    }"]
    for t in s.tables:
        L += ["", "    public static List<%s> %ss() {" % (nom_classe(t), nom_classe(t).lower()),
              "        return Collections.unmodifiableList(%sS);" % t.nom, "    }"]
    L += ["}", ""]
    return "\n".join(L)


def gen_sql(s):
    L = ["-- Script SQL généré par Acceleo (generateCredit.mtl) - schéma : %s" % s.nom, ""]
    for t in s.tables:
        defs = ["    %s %s NOT NULL" % (c.nom, TYPE_SQL[c.typeSql]) for c in t.colonnes]
        defs += ["    PRIMARY KEY (%s)" % c.nom for c in t.colonnes if c.clePrimaire]
        for c in t.colonnes:
            if c.cible is not None:
                pk = [x.nom for x in c.cible.colonnes if x.clePrimaire][0]
                defs.append("    FOREIGN KEY (%s) REFERENCES %s (%s)" % (c.nom, c.cible.nom, pk))
        L += ["CREATE TABLE %s (" % t.nom, ",\n".join(defs), ");", ""]
    for t in s.tables:
        noms = ", ".join(c.nom for c in t.colonnes)
        for lg in t.lignes:
            vals = ", ".join("'%s'" % c.valeur.replace("'", "''") if t.colonnes[c.colonne[1]].typeSql == "VARCHAR"
                             else c.valeur for c in lg)
            L.append("INSERT INTO %s (%s) VALUES (%s);" % (t.nom, noms, vals))
        L.append("")
    return "\n".join(L)


def anciennes_zones(chemin):
    if not os.path.exists(chemin):
        return {}
    return {(m.group(1),): m.group(2) for m in ZONE_RE.finditer(lire(chemin))}


def acceleo_generer(schema, dossier_gen):
    """Écrit src-gen/ ; retourne {chemin_relatif: contenu}. Préserve les zones protégées."""
    sortie = {}
    base = "banque/credit/generated/"
    for t in schema.tables:
        rel = base + nom_classe(t) + ".java"
        sortie[rel] = gen_entite(t, anciennes_zones(os.path.join(dossier_gen, rel)))
    sortie[base + "BanqueDonnees.java"] = gen_donnees(schema)
    sortie["sql/schema.sql"] = gen_sql(schema)
    return sortie
