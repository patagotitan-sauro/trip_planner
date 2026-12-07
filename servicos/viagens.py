from dataclasses import dataclass, field
from datetime import date, time, timedelta
from typing import Protocol

STAND_BY = "stand_by"
PLANEJAMENTO = "planejamento"
CONCLUIDA = "concluida"


class ComEstadoEFim(Protocol):
    estado: str
    data_fim: date | None


@dataclass
class GruposDeViagens[T]:
    stand_by: list[T] = field(default_factory=list)
    planejamento: list[T] = field(default_factory=list)
    concluidas_por_ano: dict[int, list[T]] = field(default_factory=dict)


def agrupar_viagens[T: ComEstadoEFim](viagens: list[T]) -> GruposDeViagens[T]:
    """RN-18, RN-23: completed trips grouped by end-date year, newest year first.

    Inside planning and inside each year, the trip that ends last comes first.
    """
    grupos: GruposDeViagens[T] = GruposDeViagens()
    por_ano: dict[int, list[T]] = {}
    for viagem in viagens:
        if viagem.estado == STAND_BY:
            grupos.stand_by.append(viagem)
        elif viagem.estado == PLANEJAMENTO:
            grupos.planejamento.append(viagem)
        elif viagem.estado == CONCLUIDA:
            if viagem.data_fim is None:
                raise ValueError("Viagem concluída sem data de fim não pode ser agrupada por ano.")
            por_ano.setdefault(viagem.data_fim.year, []).append(viagem)
        else:
            raise ValueError(f"Estado de viagem desconhecido: {viagem.estado}")
    grupos.planejamento = _mais_recentes_primeiro(grupos.planejamento)
    grupos.concluidas_por_ano = {
        ano: _mais_recentes_primeiro(por_ano[ano]) for ano in sorted(por_ano, reverse=True)
    }
    return grupos


def _mais_recentes_primeiro[T: ComEstadoEFim](viagens: list[T]) -> list[T]:
    return sorted(viagens, key=lambda viagem: viagem.data_fim or date.min, reverse=True)


def validar_datas_da_viagem(
    estado: str, data_inicio: date | None, data_fim: date | None
) -> dict[str, str]:
    """RN-03: dates are required outside stand-by; the end cannot precede the start."""
    erros: dict[str, str] = {}
    if estado != STAND_BY:
        if data_inicio is None:
            erros["data_inicio"] = "Informe a data de início."
        if data_fim is None:
            erros["data_fim"] = "Informe a data de fim."
    if data_inicio and data_fim and data_fim < data_inicio:
        erros["data_fim"] = "A data de fim não pode ser anterior à data de início."
    return erros


NUMERO_DE_PESSOAS_MINIMO = 1
NUMERO_DE_PESSOAS_MAXIMO = 4
NUMERO_DE_PESSOAS_PADRAO = 2

NUMERO_DE_DIAS_MINIMO = 1
NUMERO_DE_DIAS_MAXIMO = 90


def validar_numero_de_pessoas(numero: int | None) -> str | None:
    """RN-29: one to four people, two by default."""
    if numero is None:
        return "Informe o número de pessoas."
    if not NUMERO_DE_PESSOAS_MINIMO <= numero <= NUMERO_DE_PESSOAS_MAXIMO:
        return "Informe de 1 a 4 pessoas."
    return None


def validar_numero_de_dias(estado: str, numero: int | None) -> str | None:
    """RN-31: a stand-by trip declares how many days it would last, so the itinerary can
    offer day numbers inside that range. Trips with dates derive the count from them."""
    if estado != STAND_BY:
        return None
    if numero is None:
        return "Informe o número de dias da viagem."
    if not NUMERO_DE_DIAS_MINIMO <= numero <= NUMERO_DE_DIAS_MAXIMO:
        return f"Informe de {NUMERO_DE_DIAS_MINIMO} a {NUMERO_DE_DIAS_MAXIMO} dias."
    return None


def dias_da_viagem(
    estado: str, data_inicio: date | None, data_fim: date | None, numero_de_dias: int | None
) -> int | None:
    """RN-31: how many days the trip lasts, or None when it cannot be known.

    Outside stand-by the count comes from the dates (both ends included); in stand-by it is
    the declared number. A trip with neither has no day range to offer.
    """
    if estado != STAND_BY and data_inicio and data_fim:
        return (data_fim - data_inicio).days + 1
    return numero_de_dias


def motivo_de_bloqueio_da_conclusao(gastos_planejados: int) -> str | None:
    """RN-27: a trip cannot be completed while it has planned expenses."""
    if gastos_planejados:
        return "Efetive ou exclua os gastos planejados antes de concluir a viagem."
    return None


def motivo_de_bloqueio_por_saldo(saldos: int) -> str | None:
    """RN-43: a trip cannot be completed while it still holds foreign currency."""
    if saldos:
        return "Gaste ou saque o saldo de moeda estrangeira antes de concluir a viagem."
    return None


def pode_excluir_viagem(estado: str) -> bool:
    """RN-06: completed trips stay in the history; the others can be deleted."""
    return estado in (STAND_BY, PLANEJAMENTO)


# RN-18: a stand-by trip is completed only after going back to planning.
TRANSICOES: dict[str, tuple[str, ...]] = {
    STAND_BY: (PLANEJAMENTO,),
    PLANEJAMENTO: (STAND_BY, CONCLUIDA),
    CONCLUIDA: (PLANEJAMENTO,),
}


def estados_de_destino(estado: str) -> tuple[str, ...]:
    return TRANSICOES.get(estado, ())


def nova_posicao_da_atividade(
    para: str, data: date | None, dia: int | None, data_inicio: date | None
) -> tuple[date | None, int | None]:
    """RN-18: convert an activity between date and numbered day when crossing stand-by.

    `data_inicio` is the start date the day numbers refer to: the old one when going to
    stand-by and the new one when leaving it. Day 1 is the start date.
    """
    if data_inicio is None:
        return data, dia
    if para == STAND_BY and data is not None:
        novo_dia = (data - data_inicio).days + 1
        # An activity before the start date has no valid day, so it keeps its date.
        return (None, novo_dia) if novo_dia >= 1 else (data, dia)
    if para == PLANEJAMENTO and dia is not None:
        return data_inicio + timedelta(days=dia - 1), None
    return data, dia


def validar_posicao_da_atividade(
    estado: str,
    data: date | None,
    dia: int | None,
    *,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    numero_de_dias: int | None = None,
) -> dict[str, str]:
    """RN-18, RN-30, RN-31: a numbered day in stand-by, a date inside the trip period otherwise.

    The period and the day count are optional so the rule can be checked without a trip; when
    they are unknown the matching bound is not enforced.
    """
    if estado == STAND_BY:
        if dia is None:
            return {"dia": "Informe o número do dia."}
        if dia < 1:
            return {"dia": "O número do dia deve ser 1 ou maior."}
        if numero_de_dias is not None and dia > numero_de_dias:
            return {"dia": f"O número do dia deve ser no máximo {numero_de_dias}."}
        return {}
    if data is None:
        return {"data": "Informe a data."}
    if data_inicio and data_fim and not data_inicio <= data <= data_fim:
        return {"data": "A data deve estar dentro do período da viagem."}
    return {}


class ComPosicaoNoRoteiro(Protocol):
    data: date | None
    dia: int | None
    hora: time | None


@dataclass
class GrupoDoRoteiro[T]:
    chave: date | int | None  # date, or day number in stand-by; None when missing
    atividades: list[T]


def agrupar_roteiro[T: ComPosicaoNoRoteiro](
    atividades: list[T], estado: str
) -> list[GrupoDoRoteiro[T]]:
    """RN-18: group by day number in stand-by and by date otherwise; items without it go last."""
    por_chave: dict[date | int | None, list[T]] = {}
    for atividade in atividades:
        chave = atividade.dia if estado == STAND_BY else atividade.data
        por_chave.setdefault(chave, []).append(atividade)

    chaves = sorted(chave for chave in por_chave if chave is not None)
    if None in por_chave:
        chaves.append(None)
    return [
        GrupoDoRoteiro(
            chave,
            # sorted() is stable, so activities at the same time keep their input order.
            sorted(por_chave[chave], key=lambda a: (a.hora is None, a.hora or time.min)),
        )
        for chave in chaves
    ]
