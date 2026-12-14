package org.banque.creditdsl;

import java.io.File;
import java.io.IOException;

import org.eclipse.emf.common.util.Diagnostic;
import org.eclipse.emf.common.util.URI;
import org.eclipse.emf.ecore.EObject;
import org.eclipse.emf.ecore.resource.Resource;
import org.eclipse.emf.ecore.util.Diagnostician;
import org.eclipse.emf.ecore.util.EcoreUtil;
import org.eclipse.emf.ecore.xmi.impl.XMIResourceImpl;
import org.eclipse.xtext.resource.XtextResourceSet;

import com.google.inject.Injector;

/**
 * Convertit un texte du DSL (.credit) en modèle XMI (.xmi) conforme au métamodèle banqueCredit.
 * Usage : java CreditToXmi modeles/banque_test.credit modeles/banque_test.xmi
 * (Run As > Java Application avec le classpath du projet org.banque.creditdsl.)
 */
public class CreditToXmi {

	public static void main(String[] args) throws IOException {
		if (args.length != 2) {
			System.err.println("Usage : CreditToXmi <entree.credit> <sortie.xmi>");
			System.exit(1);
		}
		Injector injector = new CreditDslStandaloneSetup().createInjectorAndDoEMFRegistration();
		XtextResourceSet rs = injector.getInstance(XtextResourceSet.class);
		rs.addLoadOption(org.eclipse.xtext.resource.XtextResource.OPTION_RESOLVE_ALL, Boolean.TRUE);

		Resource in = rs.getResource(URI.createFileURI(new File(args[0]).getAbsolutePath()), true);
		EcoreUtil.resolveAll(in);
		if (!in.getErrors().isEmpty()) {
			in.getErrors().forEach(e -> System.err.println("Erreur DSL : " + e));
			System.exit(2);
		}
		EObject racine = in.getContents().get(0);
		Diagnostic diag = Diagnostician.INSTANCE.validate(racine);
		if (diag.getSeverity() == Diagnostic.ERROR) {
			diag.getChildren().forEach(d -> System.err.println("Contrainte violée : " + d.getMessage()));
			System.exit(3);
		}

		Resource out = new XMIResourceImpl(URI.createFileURI(new File(args[1]).getAbsolutePath()));
		out.getContents().addAll(EcoreUtil.copyAll(in.getContents()));
		out.save(null);
		System.out.println("Modèle écrit : " + args[1]);
	}
}
