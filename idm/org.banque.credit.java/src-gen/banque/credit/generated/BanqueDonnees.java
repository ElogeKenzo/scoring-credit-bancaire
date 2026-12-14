package banque.credit.generated;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Données du modèle relationnel (banque_relationnel.xmi), générées par Acceleo.
 */
public final class BanqueDonnees {
    public static final String SCHEMA = "Agence Centrale de Douala";
    private static final List<Client> CLIENTS = new ArrayList<>();
    private static final List<Demande> DEMANDES = new ArrayList<>();

    static {
        CLIENTS.add(new Client(1, "C001", "Mballa Jean", 35, 650000, 120000, 0, 18, 82));
        CLIENTS.add(new Client(2, "C002", "Nguemo Aline", 28, 420000, 150000, 1, 36, 54));
        CLIENTS.add(new Client(3, "C003", "Tchoua Paul", 45, 1200000, 300000, 0, 25, 75));
        CLIENTS.add(new Client(4, "C004", "Fotso Marie", 52, 300000, 180000, 3, 60, 10));
        CLIENTS.add(new Client(5, "C005", "Kamga Eric", 23, 250000, 40000, 0, 16, 84));
        CLIENTS.add(new Client(6, "C006", "Essomba Claire", 41, 900000, 500000, 2, 56, 24));
        DEMANDES.add(new Demande(1, "D001", 1, "CONSOMMATION", 2000000, 24, 9.5, 91829, 33, "ACCEPTEE"));
        DEMANDES.add(new Demande(2, "D002", 1, "AUTO", 8000000, 60, 8.0, 162211, 43, "A_ETUDIER"));
        DEMANDES.add(new Demande(3, "D003", 2, "CONSOMMATION", 1500000, 18, 10.0, 90086, 57, "A_ETUDIER"));
        DEMANDES.add(new Demande(4, "D004", 3, "IMMOBILIER", 45000000, 240, 6.5, 335508, 53, "A_ETUDIER"));
        DEMANDES.add(new Demande(5, "D005", 4, "CONSOMMATION", 1000000, 12, 12.0, 88849, 90, "REFUSEE"));
        DEMANDES.add(new Demande(6, "D006", 5, "AUTO", 3500000, 36, 7.5, 108872, 60, "A_ETUDIER"));
        DEMANDES.add(new Demande(7, "D007", 6, "IMMOBILIER", 30000000, 180, 7.0, 269648, 86, "REFUSEE"));
        DEMANDES.add(new Demande(8, "D008", 5, "CONSOMMATION", 500000, 10, 0.0, 50000, 36, "ACCEPTEE"));
    }

    private BanqueDonnees() {
    }

    public static List<Client> clients() {
        return Collections.unmodifiableList(CLIENTS);
    }

    public static List<Demande> demandes() {
        return Collections.unmodifiableList(DEMANDES);
    }
}
