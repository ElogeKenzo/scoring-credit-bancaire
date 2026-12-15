"""Machine à états : chaque couple d'états est vérifié."""

from itertools import product

import pytest

from app.domain.etats import (
    StatutDemande as S,
)
from app.domain.etats import (
    TransitionInterditeError,
    check_transition,
)

AUTORISEES = {
    (S.BROUILLON, S.SOUMISE),
    (S.BROUILLON, S.ANNULEE),
    (S.SOUMISE, S.EVALUEE),
    (S.EVALUEE, S.APPROUVEE),
    (S.EVALUEE, S.EN_ETUDE),
    (S.EVALUEE, S.REJETEE),
    (S.EVALUEE, S.ANNULEE),
    (S.EN_ETUDE, S.APPROUVEE),
    (S.EN_ETUDE, S.REJETEE),
    (S.EN_ETUDE, S.BROUILLON),
    (S.EN_ETUDE, S.ANNULEE),
    (S.REJETEE, S.EN_ETUDE),
}


@pytest.mark.parametrize(("origin", "target"), list(product(S, S)))
def test_every_pair(origin: S, target: S) -> None:
    if (origin, target) in AUTORISEES:
        check_transition(origin, target)
    else:
        with pytest.raises(TransitionInterditeError):
            check_transition(origin, target)
