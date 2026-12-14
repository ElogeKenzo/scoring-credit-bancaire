package banque.credit.generated;

/**
 * Classe générée par Acceleo (generateCredit.mtl) depuis la table CLIENT.
 * Ne pas modifier en dehors de la zone protégée.
 */
public final class Client {
    private final int id;
    private final String identifiant;
    private final String nom;
    private final int age;
    private final int revenu;
    private final int charges;
    private final int incidents;
    private final int ratioEndettement;
    private final int score;

    public Client(int id, String identifiant, String nom, int age, int revenu, int charges, int incidents, int ratioEndettement, int score) {
        this.id = id;
        this.identifiant = identifiant;
        this.nom = nom;
        this.age = age;
        this.revenu = revenu;
        this.charges = charges;
        this.incidents = incidents;
        this.ratioEndettement = ratioEndettement;
        this.score = score;
    }

    public int getId() {
        return id;
    }

    public String getIdentifiant() {
        return identifiant;
    }

    public String getNom() {
        return nom;
    }

    public int getAge() {
        return age;
    }

    public int getRevenu() {
        return revenu;
    }

    public int getCharges() {
        return charges;
    }

    public int getIncidents() {
        return incidents;
    }

    public int getRatioEndettement() {
        return ratioEndettement;
    }

    public int getScore() {
        return score;
    }

    @Override
    public String toString() {
        return "Client{" + "id=" + id + ", " + "identifiant=" + identifiant + ", " + "nom=" + nom + ", " + "age=" + age + ", " + "revenu=" + revenu + ", " + "charges=" + charges + ", " + "incidents=" + incidents + ", " + "ratioEndettement=" + ratioEndettement + ", " + "score=" + score + "}";
    }

    // Start of user code methodes
    // Méthode manuelle conservée à chaque régénération.
    public boolean estProfilSur() {
        return score >= 60 && incidents == 0;
    }
    // End of user code
}
