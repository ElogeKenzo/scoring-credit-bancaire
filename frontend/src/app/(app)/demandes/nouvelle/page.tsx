import { PageHeader } from "@/components/page-header";
import { DemandeForm } from "@/features/demande-form";

export default function NouvelleDemandePage() {
  return (
    <>
      <PageHeader title="Nouvelle demande de crédit" />
      <DemandeForm />
    </>
  );
}
