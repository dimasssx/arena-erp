"""Servico do Modulo Financeiro (sincronizacao de atrasos, baixas, fluxo de caixa e despesas fixas)."""

from __future__ import annotations

from datetime import date
from typing import Any

from database.connection import get_connection, get_transaction
from repositories import financeiro_repo
from services import BusinessRuleError


def sincronizar_atrasos() -> int:
    with get_transaction() as conn:
        return financeiro_repo.sync_overdue_lancamentos(conn)


def listar_lancamentos(
    tipo: str | None = None,
    status: str | None = None,
    cliente_id: int | None = None,
    fornecedor_id: int | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return financeiro_repo.list_lancamentos(
            conn,
            tipo=tipo,
            status=status,
            cliente_id=cliente_id,
            fornecedor_id=fornecedor_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )


def dar_baixa_lancamento(
    lancamento_id: int,
    data_pagamento: date,
    forma_pagamento: str,
) -> None:
    if not forma_pagamento:
        raise BusinessRuleError("Selecione a forma de pagamento para dar baixa.")

    with get_transaction() as conn:
        lanc = financeiro_repo.get_lancamento_by_id(conn, lancamento_id)
        if not lanc:
            raise BusinessRuleError("Lancamento financeiro nao encontrado.")
        if lanc["status"] not in ("PENDENTE", "ATRASADO"):
            raise BusinessRuleError(
                f"Lancamento #{lancamento_id} nao pode receber baixa (status atual: {lanc['status']})."
            )
        financeiro_repo.baixar_lancamento(conn, lancamento_id, data_pagamento, forma_pagamento)


def cancelar_lancamento(lancamento_id: int) -> None:
    with get_transaction() as conn:
        lanc = financeiro_repo.get_lancamento_by_id(conn, lancamento_id)
        if not lanc:
            raise BusinessRuleError("Lancamento financeiro nao encontrado.")
        if lanc["status"] not in ("PENDENTE", "ATRASADO"):
            raise BusinessRuleError("Apenas lancamentos PENDENTES ou ATRASADOS podem ser cancelados.")
        financeiro_repo.cancelar_lancamento(conn, lancamento_id)


def obter_resumo_fluxo_caixa(
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> dict[str, float]:
    with get_connection() as conn:
        return financeiro_repo.get_fluxo_caixa_resumo(conn, data_inicio=data_inicio, data_fim=data_fim)


def listar_lancamentos_fluxo_caixa(
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return financeiro_repo.list_lancamentos_fluxo_caixa(conn, data_inicio=data_inicio, data_fim=data_fim)


def lancar_despesa_fixa(
    descricao: str,
    valor: float,
    data_vencimento: date,
    fornecedor_id: int | None,
    ja_pago: bool,
    forma_pagamento: str | None,
    created_by: str,
) -> int:
    desc_clean = (descricao or "").strip()
    if not desc_clean:
        raise BusinessRuleError("Informe a descricao da despesa fixa (ex: Energia, Agua, Internet).")
    if valor <= 0:
        raise BusinessRuleError("O valor da despesa deve ser maior que zero.")
    if ja_pago and not forma_pagamento:
        raise BusinessRuleError("Informe a forma de pagamento para despesas ja quitadas.")

    hoje = date.today()
    if ja_pago:
        status = "PAGO"
        data_pag = hoje
    else:
        status = "ATRASADO" if data_vencimento < hoje else "PENDENTE"
        data_pag = None

    with get_transaction() as conn:
        return financeiro_repo.create_lancamento(
            conn,
            {
                "tipo": "DESPESA",
                "categoria": "DESPESA_FIXA",
                "descricao": desc_clean,
                "origem_modulo": "FINANCEIRO",
                "origem_id": None,
                "cliente_id": None,
                "fornecedor_id": fornecedor_id,
                "valor": round(float(valor), 2),
                "data_vencimento": data_vencimento,
                "data_pagamento": data_pag,
                "status": status,
                "forma_pagamento": forma_pagamento if ja_pago else None,
                "created_by": created_by,
            },
        )
