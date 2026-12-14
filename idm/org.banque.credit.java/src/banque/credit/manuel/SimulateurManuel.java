package banque.credit.manuel;

import banque.credit.generated.BanqueDonnees;
import banque.credit.generated.Client;
import banque.credit.generated.Demande;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * CODE MANUEL (jamais écrasé par le générateur).
 *
 * Simule le traitement des demandes de crédit à partir des classes générées
 * (banque.credit.generated) et recalcule indépendamment le scoring pour vérifier
 * que le modèle produit par la transformation ATL est cohérent.
 */
public final class SimulateurManuel {

    private SimulateurManuel() {
    }

    /** Arrondi "demi supérieur" identique à celui d'OCL. */
    private static int arrondi(double x) {
        return (int) Math.floor(x + 0.5);
    }

    static int ratio(Client c) {
        return arrondi(100.0 * c.getCharges() / c.getRevenu());
    }

    static int score(Client c) {
        return Math.max(0, 100 - ratio(c) - 10 * c.getIncidents());
    }

    /** Mensualité d'un prêt à annuités constantes, calculée avec Math.pow (méthode différente d'ATL). */
    static int mensualite(Demande d) {
        double r = d.getTaux() / 1200.0;
        if (r == 0.0) {
            return arrondi((double) d.getMontant() / d.getDuree());
        }
        double f = Math.pow(1 + r, d.getDuree());
        return arrondi(d.getMontant() * r * f / (f - 1));
    }

    static String decision(Client c, Demande d) {
        int effort = arrondi(100.0 * (c.getCharges() + mensualite(d)) / c.getRevenu());
        if (score(c) >= 60 && effort <= 40) {
            return "ACCEPTEE";
        }
        return score(c) >= 40 ? "A_ETUDIER" : "REFUSEE";
    }

    public static void main(String[] args) {
        List<Client> clients = BanqueDonnees.clients();
        List<Demande> demandes = BanqueDonnees.demandes();
        Map<String, Integer> parDecision = new HashMap<>();
        Map<String, Long> montantParDecision = new HashMap<>();
        int ecarts = 0;

        System.out.println("=== Agence : " + BanqueDonnees.SCHEMA + " ===");
        System.out.printf("%-6s %-16s %-12s %12s %6s %12s %-10s%n",
                "Dem.", "Client", "Type", "Montant", "Score", "Mensualité", "Décision");
        for (Demande d : demandes) {
            Client c = clients.get(d.getClientId() - 1);
            String attendu = decision(c, d);
            boolean ok = attendu.equals(d.getDecision())
                    && score(c) == c.getScore()
                    && Math.abs(mensualite(d) - d.getMensualite()) <= 1;
            if (!ok) {
                ecarts++;
            }
            System.out.printf("%-6s %-16s %-12s %12d %6d %12d %-10s%s%n", d.getReference(), c.getNom(),
                    d.getTypeCredit(), d.getMontant(), c.getScore(), d.getMensualite(), d.getDecision(),
                    ok ? "" : "  <-- ECART (attendu " + attendu + ")");
            parDecision.merge(d.getDecision(), 1, Integer::sum);
            montantParDecision.merge(d.getDecision(), (long) d.getMontant(), Long::sum);
        }

        System.out.println();
        System.out.println("--- Synthèse par décision ---");
        for (String k : new String[] {"ACCEPTEE", "A_ETUDIER", "REFUSEE"}) {
            System.out.printf("%-10s : %d demande(s), %d XAF%n", k,
                    parDecision.getOrDefault(k, 0), montantParDecision.getOrDefault(k, 0L));
        }
        long sers = clients.stream().filter(Client::estProfilSur).count();
        System.out.println("\nClients à profil sûr (zone protégée de Client) : " + sers + "/" + clients.size());
        System.out.println();
        if (ecarts == 0) {
            System.out.println("Contrôle de cohérence modèle/code : OK (" + demandes.size() + " demandes).");
        } else {
            System.out.println("Contrôle de cohérence modèle/code : " + ecarts + " écart(s).");
            System.exit(1);
        }
    }
}
