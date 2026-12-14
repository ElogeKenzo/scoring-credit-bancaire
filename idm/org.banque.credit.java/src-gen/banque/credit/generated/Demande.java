package banque.credit.generated;

/**
 * Classe générée par Acceleo (generateCredit.mtl) depuis la table DEMANDE.
 * Ne pas modifier en dehors de la zone protégée.
 */
public final class Demande {
    private final int id;
    private final String reference;
    private final int clientId;
    private final String typeCredit;
    private final int montant;
    private final int duree;
    private final double taux;
    private final int mensualite;
    private final int tauxEffort;
    private final String decision;

    public Demande(int id, String reference, int clientId, String typeCredit, int montant, int duree, double taux, int mensualite, int tauxEffort, String decision) {
        this.id = id;
        this.reference = reference;
        this.clientId = clientId;
        this.typeCredit = typeCredit;
        this.montant = montant;
        this.duree = duree;
        this.taux = taux;
        this.mensualite = mensualite;
        this.tauxEffort = tauxEffort;
        this.decision = decision;
    }

    public int getId() {
        return id;
    }

    public String getReference() {
        return reference;
    }

    public int getClientId() {
        return clientId;
    }

    public String getTypeCredit() {
        return typeCredit;
    }

    public int getMontant() {
        return montant;
    }

    public int getDuree() {
        return duree;
    }

    public double getTaux() {
        return taux;
    }

    public int getMensualite() {
        return mensualite;
    }

    public int getTauxEffort() {
        return tauxEffort;
    }

    public String getDecision() {
        return decision;
    }

    @Override
    public String toString() {
        return "Demande{" + "id=" + id + ", " + "reference=" + reference + ", " + "clientId=" + clientId + ", " + "typeCredit=" + typeCredit + ", " + "montant=" + montant + ", " + "duree=" + duree + ", " + "taux=" + taux + ", " + "mensualite=" + mensualite + ", " + "tauxEffort=" + tauxEffort + ", " + "decision=" + decision + "}";
    }

    // Start of user code methodes
    // Ajouter ici les méthodes manuelles (zone protégée).
    // End of user code
}
