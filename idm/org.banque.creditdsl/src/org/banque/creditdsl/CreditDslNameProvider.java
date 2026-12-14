package org.banque.creditdsl;

import org.eclipse.emf.ecore.EObject;
import org.eclipse.xtext.naming.IQualifiedNameProvider;
import org.eclipse.xtext.naming.QualifiedName;

import org.banque.credit.banqueCredit.Client;

/**
 * Le métamodèle n'a pas d'attribut "name" : les références inter-éléments
 * (demande -> client) sont donc résolues grâce à l'attribut "identifiant" du client.
 */
public class CreditDslNameProvider extends IQualifiedNameProvider.AbstractImpl {

	@Override
	public QualifiedName getFullyQualifiedName(EObject obj) {
		if (obj instanceof Client) {
			String id = ((Client) obj).getIdentifiant();
			return id == null ? null : QualifiedName.create(id);
		}
		return null;
	}
}
