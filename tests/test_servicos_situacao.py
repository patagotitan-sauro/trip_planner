from servicos.despesas import EFETIVO, PLANEJADO, pode_efetivar


def test_only_a_planned_expense_can_be_made_effective():
    assert pode_efetivar(PLANEJADO) is True
    assert pode_efetivar(EFETIVO) is False
