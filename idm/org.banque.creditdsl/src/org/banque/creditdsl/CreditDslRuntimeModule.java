package org.banque.creditdsl;

import org.eclipse.xtext.naming.IQualifiedNameProvider;

/**
 * Module Guice du langage : branche le fournisseur de noms personnalisé.
 * (AbstractCreditDslRuntimeModule est produit par GenerateCreditDsl.mwe2.)
 */
public class CreditDslRuntimeModule extends AbstractCreditDslRuntimeModule {

	public Class<? extends IQualifiedNameProvider> bindIQualifiedNameProvider() {
		return CreditDslNameProvider.class;
	}
}
