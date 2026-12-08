"""Camada de servicos (regras de negocio e transacoes atomicas)."""


class BusinessRuleError(Exception):
    """Excecao lancada quando uma regra de negocio do ERP e violada."""
