import logging

from app.application.interfaces.assinatura_repository import AssinaturaRepository
from app.domain.exceptions import AssinaturaJaExisteError
from app.domain.regras.assinatura import PRECOS
from app.domain.regras.tempo import hoje_local
from app.infrastructure.config import settings
from app.infrastructure.db.models.assinatura import AssinaturaModel, Plano, StatusAssinatura
from app.infrastructure.db.models.usuario import UsuarioModel
from app.infrastructure.pagamentos.mercadopago_client import MercadoPagoClient

logger = logging.getLogger(__name__)

FREQUENCIA_MESES = {Plano.MENSAL: 1, Plano.ANUAL: 12}


class CriarAssinatura:
    def __init__(
        self, repository: AssinaturaRepository, mercadopago_client: MercadoPagoClient
    ) -> None:
        self.repository = repository
        self.mercadopago_client = mercadopago_client

    def executar(self, usuario: UsuarioModel, plano: Plano) -> str:
        existente = self.repository.buscar_por_usuario(usuario.id)
        referencia = str(usuario.id)

        if (
            existente is not None
            and existente.status == StatusAssinatura.ATIVA
            and existente.data_expiracao is not None
            and existente.data_expiracao >= hoje_local()
        ):
            raise AssinaturaJaExisteError("Você já possui uma assinatura ativa")

        # Já existe uma assinatura paga no Mercado Pago que o Brio ainda não registrou
        # (por exemplo, o aviso de pagamento não chegou): não criamos outra por cima.
        if self.mercadopago_client.listar_assinaturas(
            usuario.email, referencia, status="authorized"
        ):
            logger.error(
                "Usuário %s tem assinatura autorizada no Mercado Pago sem estar ativa no banco",
                usuario.id,
            )
            raise AssinaturaJaExisteError(
                "Encontramos uma assinatura sua já ativa no Mercado Pago. Ela deve aparecer "
                "no Brio em instantes. Se não aparecer, entre em contato."
            )

        # Nunca deixa mais de uma assinatura pendente por usuário: links antigos
        # virariam assinaturas órfãs, que o banco não conhece.
        self.mercadopago_client.cancelar_todas(usuario.email, referencia)

        preapproval = self.mercadopago_client.criar_preapproval(
            email_pagador=usuario.email,
            valor=PRECOS[plano],
            frequencia_meses=FREQUENCIA_MESES[plano],
            motivo=f"Brio - Plano {plano.value.capitalize()}",
            referencia_externa=referencia,
            back_url=f"{settings.frontend_url}/assinatura/retorno",
            notification_url=f"{settings.backend_url}/api/v1/webhooks/mercadopago",
        )

        if existente is None:
            self.repository.criar(
                AssinaturaModel(
                    usuario_id=usuario.id,
                    plano=plano,
                    status=StatusAssinatura.PENDENTE,
                    mercadopago_preapproval_id=preapproval["id"],
                )
            )
        else:
            existente.plano = plano
            existente.status = StatusAssinatura.PENDENTE
            existente.mercadopago_preapproval_id = preapproval["id"]
            self.repository.atualizar(existente)

        return preapproval["init_point"].split("&activation=true")[0]