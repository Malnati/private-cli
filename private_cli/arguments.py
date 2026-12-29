import argparse
import sys

from . import __version__
from .api import Error
from .events import FORMATS


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(add_help=False, **kwargs)
        self._optionals.title = "Opções"
        self._positionals.title = "Argumentos"
        self.add_argument(
            "-h", "--help", action="help", help="consulte esta ajuda e saia"
        )

    def format_usage(self):
        return super().format_usage().replace("usage:", "Uso", 1)

    def format_help(self):
        return super().format_help().replace("usage:", "Uso", 1)

    def error(self, message):
        raise Error(
            f"Argumentos inválidos. Consulte {self.prog} --help e confira as opções obrigatórias."
        )


def commands(parser):
    group = parser.add_subparsers(
        required=True, dest="command", metavar="COMANDO", title="Comandos"
    )

    def add(name, description, **options):
        return group.add_parser(
            name,
            help=description,
            description=description,
            allow_abbrev=False,
            **options,
        )

    return add


def integration_commands(create):
    create("list", "Consulte os destinos por aplicação.")
    for action, description in [
        ("add", "Associe uma aplicação a um tópico autorizado."),
        ("edit", "Altere o destino, o publicador ou o formato."),
        ("check", "Confira as permissões e os aparelhos sem publicar."),
        ("remove", "Desvincule a aplicação deste perfil local."),
    ]:
        cmd = create(action, description)
        cmd.add_argument("id", help="informe o nome local da aplicação")
        if action in ("add", "edit"):
            cmd.add_argument(
                "--topic",
                required=action == "add",
                help="selecione o tópico de destino",
            )
            cmd.add_argument(
                "--publisher",
                required=action == "add",
                help="informe o ID autorizado no servidor",
            )
            cmd.add_argument(
                "--format",
                choices=FORMATS,
                help="escolha como interpretar a entrada da aplicação",
            )
            cmd.add_argument(
                "--dry-run",
                action="store_true",
                help="confira a configuração sem gravar ou enviar",
            )
        if action == "remove":
            cmd.add_argument(
                "--yes",
                action="store_true",
                required=True,
                help="confirme a remoção local",
            )


def add_version(parser):
    parser.add_argument(
        "--version",
        action="version",
        version=f"private-cli {__version__}",
        help="exiba a versão do Private CLI e saia",
    )


def parser():
    root = Parser(
        prog="private" if sys.argv[0].endswith("/private") else "private.sh",
        description="Administre o Private Topic. Use COMANDO --help para ver as opções.",
        allow_abbrev=False,
    )
    add_version(root)
    root.add_argument(
        "--json", action="store_true", help="emita um relatório JSON para automação"
    )
    root.add_argument(
        "--provider",
        default="default",
        metavar="ID",
        help="selecione um perfil de provider list",
    )
    add = commands(root)
    add(
        "overview", "Confira tópicos ativos, publicadores, aparelhos e pendências."
    ).add_argument("--all", action="store_true", help="inclua todos os perfis")
    for group, description in [
        ("provider", "Gerencie conexões locais."),
        ("topic", "Administre políticas remotas."),
        ("pwa", "Vincule e gerencie aparelhos."),
        ("integration", "Configure destinos de aplicações do terminal."),
    ]:
        sub = add(group, description)
        sub.set_defaults(group=group)
        create = commands(sub)
        if group == "integration":
            integration_commands(create)
        if group == "provider":
            for name, help_text in [
                ("list", "Confira os perfis."),
                ("add", "Cadastre uma conexão."),
                ("edit", "Atualize a conexão."),
                ("link", "Configure o PWA pelo link."),
                ("remove", "Exclua a conexão local."),
            ]:
                cmd = create(name, help_text)
                if name != "list":
                    cmd.add_argument("id", help="informe o ID local do perfil")
                if name in ("add", "edit"):
                    cmd.add_argument("--name", help="defina o nome de exibição")
                    cmd.add_argument(
                        "--server",
                        required=name == "add",
                        help="informe a origem HTTPS do Private Topic",
                    )
                    cmd.add_argument(
                        "--pwa",
                        required=name == "add",
                        help="informe a origem HTTPS do PWA",
                    )
                    cmd.add_argument(
                        "--prefix",
                        help="defina o prefixo das variáveis de ambiente, sem _ final",
                    )
                if name == "link":
                    cmd.add_argument(
                        "--qr", action="store_true", help="mostre o QR Code no terminal"
                    )
                if name == "remove":
                    cmd.add_argument(
                        "--yes",
                        required=True,
                        action="store_true",
                        help="confirme a exclusão local",
                    )
        if group == "topic":
            listing = create("list", "Liste as políticas.")
            listing.add_argument(
                "--all", action="store_true", help="pesquise em todos os perfis"
            )
            listing.add_argument(
                "--search",
                default="",
                help="filtre por tópico, perfil, domínio ou publicador",
            )
            for name, help_text in [
                ("create", "Cadastre um tópico."),
                ("edit", "Altere os campos informados."),
                ("enable", "Reative o tópico."),
                ("disable", "Suspenda novos envios."),
                (
                    "remove",
                    "Desative e retire os publicadores, preservando o registro.",
                ),
            ]:
                cmd = create(name, help_text)
                cmd.add_argument("topic", help="informe o nome do tópico")
                if name in ("create", "edit"):
                    cmd.add_argument(
                        "--ttl",
                        type=int,
                        help="defina a validade de 1 a 86400 segundos",
                    )
                    cmd.add_argument(
                        "--once",
                        action=argparse.BooleanOptionalAction,
                        help="configure leitura única",
                    )
                    cmd.add_argument(
                        "--enabled",
                        action=argparse.BooleanOptionalAction,
                        help="ative ou suspenda publicações",
                    )
                    cmd.add_argument(
                        "--publishers",
                        help="substitua os IDs separados por vírgula ou use '' para limpar",
                    )
                if name == "remove":
                    cmd.add_argument(
                        "--yes",
                        required=True,
                        action="store_true",
                        help="confirme a remoção lógica",
                    )
        if group == "pwa":
            create("list", "Confira os IDs e o estado dos aparelhos.")
            create(
                "pair",
                "Inicie o registro em terminal privado. O convite substitui o anterior.",
                aliases=["register"],
            ).add_argument(
                "--qr", action="store_true", help="mostre o QR Code no terminal"
            )
            for name, help_text in [
                ("approve", "Aprove o aparelho após comparar o ID com o destinatário."),
                ("edit", "Altere o apelido local."),
                (
                    "remove",
                    "Revogue o aparelho, suas cópias, convites e todos os cadastros pendentes.",
                ),
                ("test", "Envie um teste válido por 120 s."),
                ("receipt", "Consulte a abertura do teste."),
            ]:
                cmd = create(name, help_text)
                cmd.add_argument(
                    "device", help="informe os 32 caracteres hexadecimais de pwa list"
                )
                if name in ("approve", "remove"):
                    cmd.add_argument(
                        "--confirm",
                        required=True,
                        help="digite novamente o ID completo para confirmar",
                    )
                if name == "edit":
                    cmd.add_argument(
                        "--name", required=True, help="defina o apelido local"
                    )
                if name == "test":
                    cmd.add_argument(
                        "--wait",
                        action="store_true",
                        help="aguarde a abertura no PWA até o vencimento",
                    )
                if name == "receipt":
                    cmd.add_argument(
                        "delivery", help="informe o ID da entrega de teste"
                    )
    send = add(
        "send", "Publique texto UTF-8 de stdin, arquivo ou saída de um programa."
    )
    add_version(send)
    send.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="emita um relatório JSON",
    )
    send.add_argument(
        "--provider",
        default=argparse.SUPPRESS,
        metavar="ID",
        help="selecione o perfil de destino",
    )
    target = send.add_mutually_exclusive_group(required=True)
    target.add_argument("topic", nargs="?", help="informe o tópico de destino")
    target.add_argument(
        "--integration", metavar="ID", help="use o destino e a credencial da aplicação"
    )
    sources = send.add_mutually_exclusive_group()
    sources.add_argument("--file", help="leia o texto de um arquivo")
    sources.add_argument(
        "--exec",
        dest="program",
        nargs=argparse.REMAINDER,
        help="execute um programa e publique stdout se ele terminar com sucesso",
    )
    return root
