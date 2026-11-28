from app.application.interfaces.assinatura_repository import AssinaturaRepository
from app.application.interfaces.pagamento_repository import PagamentoRepository
from app.domain.exceptions import AssinaturaNaoEncontradaError, ForaDoPrazoReembolsoError
from app.domain.regras.assinatura import esta_dentro_do_prazo_reembolso
from app.domain.regras.tempo import data_local, hoje_local
from app.infrastructure.db.models.assinatura import StatusAssinatura
from app.infrastructure.pagamentos.mercadopago_client import MercadoPagoClient


class SolicitarReembolso:
    def __init__(
        self,
        assinatura_repository: AssinaturaRepository,
        pagamento_repository: PagamentoRepository,
        mercadopago_client: MercadoPagoClient,
    ) -> None:
        self.assinatura_repository = assinatura_repository
        self.pagamento_repository = pagamento_repository
        self.mercadopago_client = mercadopago_client

    def executar(self, usuario_id: int, email: str) -> None:
        assinatura = self.assinatura_repository.buscar_por_usuario(usuario_id)
        if assinatura is None or assinatura.status != StatusAssinatura.ATIVA:
            raise AssinaturaNaoEncontradaError("Nenhuma assinatura ativa encontrada")

        primeiro_pagamento = self.pagamento_repository.primeiro_pagamento_da_assinatura(
            assinatura.id
        )
        if primeiro_pagamento is None:
            raise AssinaturaNaoEncontradaError("Nenhum pagamento encontrado para essa assinatura")

        if not esta_dentro_do_prazo_reembolso(
            data_local(primeiro_pagamento.criado_em), hoje_local()
        ):
            raise ForaDoPrazoReembolsoError("O prazo de 7 dias para reembolso já passou")

        # ORDEM IMPORTA. Cada passo levanta erro se o Mercado Pago recusar, e o banco
        # só é alterado no fim. Se algo falhar no meio, o pior estado é "assinatura
        # cancelada e dinheiro ainda não devolvido": seguro, e dá para tentar de novo
        # (cancelar e devolver são idempotentes). O contrário, devolver o dinheiro e
        # deixar a assinatura cobrando, é o defeito que queremos impedir.

        # 1) Encerra toda cobrança futura deste usuário, e não só o id guardado no banco
        self.mercadopago_client.cancelar_todas(email, str(usuario_id))
        if assinatura.mercadopago_preapproval_id:
            self.mercadopago_client.cancelar_preapproval(assinatura.mercadopago_preapproval_id)

        # 2) Devolve o dinheiro
        self.mercadopago_client.reembolsar_pagamento(primeiro_pagamento.mercadopago_payment_id)

        # 3) Só agora o banco
        assinatura.status = StatusAssinatura.CANCELADA
        assinatura.renovacao_automatica = False
        assinatura.data_expiracao = hoje_local()
        self.assinatura_repository.atualizar(assinatura)