"""Utilizadores, equipas, perfis de acesso e matriz de permissões.

Distinção fundamental (Especificação §29/§35):
- *perfil de acesso* (Administrador, Responsável de Equipa, Consultor, Assistente)
  determina o que a pessoa pode fazer na aplicação;
- *função comercial* (ex.: Agente de Angariação) é apenas informativa;
- o papel comercial de uma Entidade (proprietário, comprador…) nada tem a ver
  com acesso à aplicação.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class Perfil(models.TextChoices):
    ADMINISTRADOR = "administrador", "Administrador"
    RESPONSAVEL = "responsavel", "Responsável de Equipa"
    CONSULTOR = "consultor", "Consultor"
    ASSISTENTE = "assistente", "Assistente"


class Operacao(models.TextChoices):
    CONSULTAR = "consultar", "Consultar"
    CRIAR = "criar", "Criar"
    EDITAR = "editar", "Editar"
    ELIMINAR = "eliminar", "Eliminar / enviar para lixeira"
    RESTAURAR = "restaurar", "Restaurar"
    APROVAR = "aprovar", "Aprovar"
    EXPORTAR = "exportar", "Exportar"
    PARTILHAR = "partilhar", "Partilhar"
    TRANSFERIR = "transferir", "Transferir"
    ADMINISTRAR = "administrar", "Administrar configurações"


class Ambito(models.TextChoices):
    """Que registos uma permissão abrange. A ordem é crescente."""

    NENHUM = "nenhum", "Nenhum"
    ATRIBUIDOS = "atribuidos", "Atribuídos ou partilhados"
    EQUIPA = "equipa", "Da equipa"
    TODOS = "todos", "Todos"


ORDEM_AMBITO = {Ambito.NENHUM: 0, Ambito.ATRIBUIDOS: 1, Ambito.EQUIPA: 2, Ambito.TODOS: 3}


class Equipa(models.Model):
    nome = models.CharField(max_length=120, unique=True)
    ativa = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "equipa"
        verbose_name_plural = "equipas"

    def __str__(self):
        return self.nome


class GestorUtilizadores(BaseUserManager):
    use_in_migrations = True

    def _criar(self, email, password, **campos):
        if not email:
            raise ValueError("O email é obrigatório.")
        email = self.normalize_email(email).lower()
        utilizador = self.model(email=email, **campos)
        utilizador.set_password(password)
        utilizador.save(using=self._db)
        return utilizador

    def create_user(self, email, password=None, **campos):
        campos.setdefault("is_staff", False)
        campos.setdefault("is_superuser", False)
        return self._criar(email, password, **campos)

    def create_superuser(self, email, password=None, **campos):
        campos.setdefault("is_staff", True)
        campos.setdefault("is_superuser", True)
        campos.setdefault("perfil", Perfil.ADMINISTRADOR)
        return self._criar(email, password, **campos)


class Utilizador(AbstractUser):
    """Conta individual de acesso. O login é feito pelo email."""

    username = None
    email = models.EmailField("email", unique=True)
    nome = models.CharField(max_length=150)
    perfil = models.CharField(max_length=20, choices=Perfil.choices, default=Perfil.CONSULTOR)
    equipa = models.ForeignKey(Equipa, null=True, blank=True, on_delete=models.PROTECT, related_name="membros")
    funcao_comercial = models.CharField(
        "função comercial", max_length=80, blank=True, help_text="Informativa; não concede acessos."
    )
    # Dados profissionais (Equipa, D-41)
    identificacao_profissional = models.CharField(
        "identificação profissional", max_length=60, blank=True, help_text="Ex.: n.º de cartão de consultor."
    )
    nif = models.CharField("NIF", max_length=20, blank=True)
    telefone = models.CharField(max_length=30, blank=True)
    telefone_e164 = models.CharField(max_length=20, blank=True, editable=False)
    # Comissão habitual do membro (D-48): o CRM propõe-na em cada comissão, onde pode ser mudada.
    # «percentagem»: x% da componente angariação e y% da venda; «deducao»: a componente menos um valor fixo.
    comissao_modo = models.CharField(
        "forma de cálculo da comissão", max_length=12, blank=True,
        choices=[
            ("percentagem", "Percentagem de cada componente"),
            ("deducao", "Valor fixo para a agência (o resto para o consultor)"),
        ],
    )  # fmt: skip
    comissao_pct_angariacao = models.DecimalField(
        "% da componente angariação", max_digits=5, decimal_places=2, null=True, blank=True
    )
    comissao_pct_venda = models.DecimalField(
        "% da componente venda", max_digits=5, decimal_places=2, null=True, blank=True
    )
    comissao_deducao = models.DecimalField(
        "valor fixo que fica para a agência (€)", max_digits=12, decimal_places=2, null=True, blank=True
    )

    first_name = None
    last_name = None

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nome"]

    objects = GestorUtilizadores()

    class Meta:
        ordering = ["nome"]
        verbose_name = "utilizador"
        verbose_name_plural = "utilizadores"
        constraints = [models.UniqueConstraint(Lower("email"), name="utilizador_email_unico_ci")]

    def __str__(self):
        return self.nome or self.email

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)

    @property
    def e_administrador(self) -> bool:
        return self.is_active and (self.perfil == Perfil.ADMINISTRADOR or self.is_superuser)


class PermissaoPerfil(models.Model):
    """Matriz configurável: perfil × módulo × operação → âmbito."""

    perfil = models.CharField(max_length=20, choices=Perfil.choices)
    modulo = models.CharField(max_length=40)
    operacao = models.CharField(max_length=20, choices=Operacao.choices)
    ambito = models.CharField(max_length=12, choices=Ambito.choices, default=Ambito.NENHUM)

    class Meta:
        verbose_name = "permissão de perfil"
        verbose_name_plural = "permissões de perfil"
        constraints = [models.UniqueConstraint(fields=["perfil", "modulo", "operacao"], name="permissao_perfil_unica")]

    def __str__(self):
        return f"{self.get_perfil_display()} · {self.modulo} · {self.operacao} → {self.ambito}"


class PermissaoUtilizador(models.Model):
    """Exceção individual que substitui o âmbito do perfil para um utilizador."""

    utilizador = models.ForeignKey(Utilizador, on_delete=models.CASCADE, related_name="permissoes_proprias")
    modulo = models.CharField(max_length=40)
    operacao = models.CharField(max_length=20, choices=Operacao.choices)
    ambito = models.CharField(max_length=12, choices=Ambito.choices)

    class Meta:
        verbose_name = "permissão individual"
        verbose_name_plural = "permissões individuais"
        constraints = [
            models.UniqueConstraint(fields=["utilizador", "modulo", "operacao"], name="permissao_utilizador_unica")
        ]

    def __str__(self):
        return f"{self.utilizador} · {self.modulo} · {self.operacao} → {self.ambito}"


class ConfiguracaoMFA(models.Model):
    utilizador = models.OneToOneField(Utilizador, on_delete=models.CASCADE, related_name="mfa")
    segredo_cifrado = models.TextField()
    ativa = models.BooleanField(default=False)
    ativada_em = models.DateTimeField(null=True, blank=True)
    ultimo_passo = models.BigIntegerField(default=0, help_text="Último passo TOTP aceite (anti-reutilização).")

    class Meta:
        verbose_name = "autenticação em dois passos"
        verbose_name_plural = "autenticações em dois passos"

    def __str__(self):
        return f"MFA de {self.utilizador} ({'ativa' if self.ativa else 'pendente'})"


class CodigoRecuperacaoMFA(models.Model):
    utilizador = models.ForeignKey(Utilizador, on_delete=models.CASCADE, related_name="codigos_recuperacao")
    codigo_hash = models.CharField(max_length=128)
    usado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "código de recuperação MFA"
        verbose_name_plural = "códigos de recuperação MFA"

    def __str__(self):
        return f"Código de {self.utilizador} ({'usado' if self.usado_em else 'disponível'})"
