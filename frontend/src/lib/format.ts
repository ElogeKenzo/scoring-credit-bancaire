/** Formats français : séparateur de milliers, jj/mm/aaaa, heure du Cameroun (NF-12). */
const nombre = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 4 });
const jour = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeZone: "Africa/Douala" });
const instant = new Intl.DateTimeFormat("fr-FR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Africa/Douala",
});

/** Espace insécable ordinaire : l'espace fine de fr-FR se voit mal à l'écran. */
export const formatNombre = (value: number) => nombre.format(value).replace(/\u202f/g, "\u00a0");
export const formatXaf = (value: number) => `${formatNombre(value)}\u00a0XAF`;
export const formatPourcent = (value: number) => `${formatNombre(value)}\u00a0%`;
export const formatInstant = (iso: string) => instant.format(new Date(iso)).replace(",", "");
export const formatJour = (iso: string) => jour.format(new Date(iso));

/** Date sans heure (AAAA-MM-JJ) : aucun fuseau ne doit la décaler. */
export const formatDate = (iso: string) => iso.split("-").reverse().join("/");

export function formatDuree(secondes: number): string {
  if (secondes < 60) return "moins d'une minute";
  const minutes = Math.round(secondes / 60);
  if (minutes < 60) return `${minutes} min`;
  const heures = Math.floor(minutes / 60);
  if (heures < 24) return minutes % 60 ? `${heures} h ${minutes % 60} min` : `${heures} h`;
  const jours = Math.floor(heures / 24);
  return heures % 24 ? `${jours} j ${heures % 24} h` : `${jours} j`;
}
