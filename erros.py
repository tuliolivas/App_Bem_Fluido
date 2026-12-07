"""
Tradução das exceções do PostgreSQL/psycopg para mensagens amigáveis ao usuário.
Conforme Seção 8.2 do SDD.
"""

import psycopg
from psycopg import errors


def traduzir_erro(exc: Exception) -> str:
    """Converte exceções do psycopg em mensagens claras sem expor SQL interno."""
    if isinstance(exc, errors.RaiseException):
        # Mensagens lançadas por RAISE EXCEPTION nas procedures e gatilhos
        return exc.diag.message_primary or "Regra de negócio violada."

    if isinstance(exc, errors.InsufficientPrivilege):
        return "Seu perfil não tem permissão para esta operação."

    if isinstance(exc, errors.UniqueViolation):
        restricao = exc.diag.constraint_name or ""
        if "email" in restricao:
            return "O e-mail informado já está cadastrado."
        if "cpf" in restricao:
            return "O CPF informado já está cadastrado."
        if "cnpj" in restricao:
            return "O CNPJ informado já está cadastrado."
        return "O dado informado já está cadastrado."

    if isinstance(exc, errors.ForeignKeyViolation):
        return "Não é possível remover ou alterar: há registros que dependem deste."

    if isinstance(exc, errors.CheckViolation):
        restricao = exc.diag.constraint_name or ""
        if "cep" in restricao:
            return "CEP inválido: informe exatamente 8 dígitos numéricos."
        if "cpf" in restricao:
            return "CPF inválido: informe exatamente 11 dígitos numéricos."
        if "cnpj" in restricao:
            return "CNPJ inválido: informe exatamente 14 dígitos numéricos."
        return "Valor inválido; confira o formato dos campos."

    if isinstance(exc, errors.NotNullViolation):
        return "Preencha todos os campos obrigatórios."

    if isinstance(exc, errors.DataError):
        return "Valor inválido ou longo demais para algum campo."

    if isinstance(exc, psycopg.OperationalError):
        return "Não foi possível conectar ao banco de dados."

    # Erros inesperados: registra no terminal para depuração e oculta detalhes na tela
    print(f"[ERRO BANCO INESPERADO] {type(exc).__name__}: {exc}")
    return "Erro inesperado; a operação foi desfeita."
