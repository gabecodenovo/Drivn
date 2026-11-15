"""MINECRAFT PY 3D - jogo estilo Minecraft feito com Python + Ursina.

Como rodar:
    pip install ursina
    python main.py

Controles:
    Mouse .............. olhar ao redor
    W A S D ............ andar
    Espaco ............. pular (ou subir quando estiver voando)
    Shift esquerdo ..... descer quando estiver voando
    Botao esquerdo ..... quebrar bloco / atacar zumbi
    Botao direito ...... colocar bloco
    1 2 3 4 ............ escolher o tipo de bloco
    F .................. ligar/desligar voo (apenas no modo Criativo)
    Esc ................ voltar para o menu inicial
"""

import math
import random

from ursina import *

try:
    # Ursina 8+ nao exporta o controlador em primeira pessoa no pacote raiz
    from ursina.prefabs.first_person_controller import FirstPersonController
except ImportError:  # versoes antigas ja trazem o nome no import acima
    pass

try:
    # sombreamento facial dos cubos (deixa o mundo menos "chapado")
    from ursina.shaders import basic_lighting_shader
except Exception:  # versoes antigas da engine nao possuem esse shader
    basic_lighting_shader = None


# ---------------------------------------------------------------------------
# Configuracoes gerais
# ---------------------------------------------------------------------------
RAIO_MUNDO = 7          # o mundo vai de -7 ate 6 em X e Z
DURACAO_DIA = 100.0     # segundos para um ciclo completo de dia/noite
MAX_ZUMBIS = 8
INTERVALO_ZUMBI = 4.0
DANO_QUEDA_MIN = 5.0    # altura minima (em blocos) para comecar a tomar dano

# Rotulos e cores dos blocos disponiveis (teclas 1 a 4)
BLOCOS = [
    ('Grama', color.rgb32(96, 158, 60)),
    ('Terra', color.rgb32(134, 96, 67)),
    ('Pedra', color.rgb32(126, 126, 126)),
    ('Madeira', color.rgb32(150, 104, 58)),
]

# Cores do ceu ao longo do ciclo (0.0 = meia-noite, 0.5 = meio-dia)
CEU = [
    (0.00, color.rgb32(8, 12, 32)),
    (0.20, color.rgb32(16, 20, 46)),
    (0.25, color.rgb32(235, 140, 85)),
    (0.31, color.rgb32(130, 185, 245)),
    (0.72, color.rgb32(130, 185, 245)),
    (0.79, color.rgb32(240, 120, 70)),
    (0.84, color.rgb32(24, 26, 55)),
    (1.00, color.rgb32(8, 12, 32)),
]

# Brilho do sol/ambiente ao longo do ciclo
LUZ = [
    (0.00, 0.22),
    (0.20, 0.22),
    (0.26, 0.45),
    (0.32, 0.90),
    (0.70, 1.00),
    (0.79, 0.55),
    (0.85, 0.22),
    (1.00, 0.22),
]


# ---------------------------------------------------------------------------
# Bloco do mundo
# ---------------------------------------------------------------------------
class Voxel(Entity):
    """Um cubo de 1x1x1 do terreno ou colocado pelo jogador."""

    def __init__(self, position=(0, 0, 0), tipo=0, **kwargs):
        super().__init__(
            model='cube',
            texture='white_cube',
            color=BLOCOS[tipo][1],
            position=position,
            collider='box',
            **kwargs
        )
        self.tipo = tipo
        if basic_lighting_shader is not None:
            self.shader = basic_lighting_shader


# ---------------------------------------------------------------------------
# Zumbi
# ---------------------------------------------------------------------------
class Zumbi(Entity):
    """Inimigo simples feito de cubos: persegue e ataca o jogador a noite."""

    def __init__(self, position=(0, 0, 0)):
        super().__init__(position=position)
        self.vivo = True
        self.hp = 100
        self.velocidade = random.uniform(1.7, 2.5)
        self.recarga_ataque = 0.5
        self.tempo_queimando = 0.0
        self.tempo_dano = 0.0

        self.corpo = Entity(
            parent=self, model='cube', texture='white_cube',
            color=color.rgb32(58, 112, 64), scale=(0.7, 1.1, 0.45),
            position=(0, 0.85, 0), collider='box'
        )
        self.corpo.zumbi = self  # usado pelo raycast para descobrir o dono

        self.cabeca = Entity(
            parent=self, model='cube', texture='white_cube',
            color=color.rgb32(96, 150, 84), scale=(0.52, 0.52, 0.52),
            position=(0, 1.62, 0)
        )
        self.bracos = Entity(
            parent=self, model='cube', texture='white_cube',
            color=color.rgb32(70, 126, 74), scale=(0.95, 0.22, 0.28),
            position=(0, 1.12, 0.18)
        )

        if basic_lighting_shader is not None:
            for parte in (self.corpo, self.cabeca, self.bracos):
                parte.shader = basic_lighting_shader

    def levar_dano(self, dano):
        if not self.vivo:
            return
        self.hp -= dano
        self.corpo.color = color.rgb32(190, 70, 70)
        self.tempo_dano = 0.12
        if self.hp <= 0:
            self.vivo = False

    def update(self):
        if not self.vivo or jogo is None or jogo.jogador is None:
            return

        dt = time.dt

        # Volta a cor normal depois do flash de dano
        if self.tempo_dano > 0:
            self.tempo_dano -= dt
            if self.tempo_dano <= 0:
                self.corpo.color = color.rgb32(58, 112, 64)

        # Ao amanhecer os zumbis queimam e desaparecem
        if not jogo.eh_noite():
            self.tempo_queimando += dt
            piscando = int(self.tempo_queimando * 10) % 2 == 0
            self.corpo.color = color.rgb32(230, 120, 40) if piscando else color.rgb32(50, 50, 50)
            self.y += dt * 0.6
            fator = max(0.05, 1 - self.tempo_queimando / 2.0)
            self.scale = Vec3(1, 1, 1) * fator
            if self.tempo_queimando >= 2.0:
                self.vivo = False
            return

        alvo = jogo.jogador.world_position

        # Perseguicao no plano XZ
        direcao = Vec3(alvo.x - self.x, 0, alvo.z - self.z)
        if direcao.length() > 1.2:
            direcao = direcao.normalized()
            self.position += direcao * self.velocidade * dt
            self.look_at(Vec3(alvo.x, self.y + 1.4, alvo.z))

        # Mantem o zumbi em cima do terreno
        raio = raycast(
            Vec3(self.x, self.y + 3, self.z), Vec3(0, -1, 0),
            distance=8, ignore=[self.corpo, jogo.jogador]
        )
        if raio.hit:
            self.y = raio.world_point.y

        # Ataque por contato com recarga
        self.recarga_ataque -= dt
        if distance(self.world_position, jogo.jogador.world_position) < 1.8 and self.recarga_ataque <= 0:
            self.recarga_ataque = 1.0
            jogo.dano_jogador(10)


# ---------------------------------------------------------------------------
# Gerenciador do jogo (menu, mundo, ciclo de dia/noite, HUD e regras)
# ---------------------------------------------------------------------------
class Jogo(Entity):
    def __init__(self):
        super().__init__()
        self.estado = 'menu'          # 'menu' ou 'jogando'
        self.modo = None              # 'sobrevivencia' ou 'criativo'
        self.jogador = None

        self.blocos = []
        self.ocupados = set()
        self.zumbis = []
        self.alturas = {}

        self.interface = []           # textos/botoes atuais (menu ou HUD)
        self.tipo_bloco = 0
        self.inventario = {}

        self.vida = 100
        self.vida_max = 100
        self.ciclo = 0.30             # 0.0 = meia-noite, 0.5 = meio-dia
        self.dia = 1

        self.distancia_queda = 0.0
        self.ultimo_y = 0.0
        self.timer_zumbi = 0.0
        self.recarga_ataque = 0.0
        self.voando = False
        self.mensagem_timer = 0.0

        # Iluminacao da cena
        self.sol = DirectionalLight(shadows=False, rotation=(55, -35, 0))
        self.luz_ambiente = AmbientLight(color=color.rgba(0.6, 0.6, 0.6, 1))

        self.construir_menu()

    # ----------------------------- interface ------------------------------
    def limpar_interface(self):
        for entidade in self.interface:
            destroy(entidade)
        self.interface.clear()

    def construir_menu(self, aviso=''):
        self.limpar_interface()
        # Garante que o cursor volte a aparecer no menu (o jogo o esconde)
        mouse.locked = False
        mouse.visible = True
        camera.background_color = color.rgb32(18, 22, 38)

        fundo = Entity(
            parent=camera.ui, model='quad', color=color.rgba(0, 0, 0, 0.55),
            scale=(2, 1), z=1
        )
        titulo = Text('MINECRAFT PY', origin=(0, 0), scale=3, y=0.30,
                      color=color.rgb32(120, 230, 130))
        subtitulo = Text('Python + Ursina', origin=(0, 0), scale=1, y=0.19,
                         color=color.rgb32(190, 195, 205))
        self.interface += [fundo, titulo, subtitulo]

        if aviso:
            texto_aviso = Text(aviso, origin=(0, 0), scale=1.2, y=0.10,
                               color=color.rgb32(240, 110, 100))
            self.interface.append(texto_aviso)

        botao_sobrevivencia = Button(
            text='Sobrevivencia', color=color.rgb32(60, 130, 70),
            highlight_color=color.rgb32(80, 165, 92), scale=(0.5, 0.09), y=0.02,
            on_click=Func(self.iniciar, 'sobrevivencia')
        )
        botao_criativo = Button(
            text='Criativo', color=color.rgb32(55, 95, 160),
            highlight_color=color.rgb32(75, 120, 195), scale=(0.5, 0.09), y=-0.09,
            on_click=Func(self.iniciar, 'criativo')
        )
        ajuda = Text(
            'WASD andar  |  Espaco pular  |  Clique esq. quebrar/atacar  |  '
            'Clique dir. colocar\n'
            '1-4 escolher bloco  |  F voar (Criativo)  |  Esc menu',
            origin=(0, 0), scale=0.8, y=-0.36, color=color.rgb32(195, 200, 210)
        )
        self.interface += [botao_sobrevivencia, botao_criativo, ajuda]

    def construir_hud(self):
        # Camada escura de tela: reforca visualmente a noite/entardecer
        self.camada_noite = Entity(
            parent=camera.ui, model='quad', color=color.rgba(4, 6, 20, 0.0),
            scale=(2, 1), z=1, enabled=False
        )
        self.interface.append(self.camada_noite)

        self.texto_info = Text('', origin=(-0.5, 0.5), position=(-0.86, 0.47), scale=0.85)
        self.texto_bloco = Text('', origin=(-0.5, 0.5), position=(-0.86, 0.42), scale=0.85)
        self.texto_extra = Text('', origin=(0.5, 0.5), position=(0.86, 0.47), scale=0.85)
        self.texto_aviso = Text('', origin=(0, 0), y=-0.22, scale=1.1, color=color.yellow)
        self.interface += [self.texto_info, self.texto_bloco, self.texto_extra, self.texto_aviso]

        if self.modo == 'sobrevivencia':
            self.barra_fundo = Entity(
                parent=camera.ui, model='quad', color=color.rgba(0, 0, 0, 0.55),
                scale=(0.42, 0.03), position=(-0.73, -0.42), origin=(-0.5, 0)
            )
            self.barra_vida = Entity(
                parent=camera.ui, model='quad', color=color.rgb32(210, 55, 55),
                scale=(0.42, 0.024), position=(-0.73, -0.42), origin=(-0.5, 0), z=-0.01
            )
            self.texto_vida = Text('', origin=(-0.5, 0.5), position=(-0.73, -0.355), scale=0.85)
            self.interface += [self.barra_fundo, self.barra_vida, self.texto_vida]

    def avisar(self, texto):
        if getattr(self, 'texto_aviso', None):
            self.texto_aviso.text = texto
            self.mensagem_timer = 2.0

    def atualizar_hud(self):
        if not self.jogador:
            return
        hora = int(self.ciclo * 24) % 24
        periodo = 'Noite' if self.eh_noite() else 'Dia'
        self.texto_info.text = '{}  |  Dia {}  |  {:02d}h'.format(self.nome_modo(), self.dia, hora)

        if self.modo == 'criativo':
            self.texto_bloco.text = 'Bloco: {} [1-4]  |  Voo: {}'.format(
                BLOCOS[self.tipo_bloco][0], 'ON' if self.voando else 'OFF')
        else:
            self.texto_bloco.text = 'Bloco: {} [1-4]  |  Inventario: {}'.format(
                BLOCOS[self.tipo_bloco][0], self.resumo_inventario())

        self.texto_extra.text = '{}  |  Zumbis: {}'.format(periodo, len(self.zumbis))

        if self.modo == 'sobrevivencia':
            self.barra_vida.scale_x = 0.42 * max(0.0, self.vida / self.vida_max)
            self.texto_vida.text = 'VIDA {}/{}'.format(int(self.vida), self.vida_max)

        if self.mensagem_timer > 0:
            self.mensagem_timer -= time.dt
            if self.mensagem_timer <= 0:
                self.texto_aviso.text = ''

    def nome_modo(self):
        return 'Sobrevivencia' if self.modo == 'sobrevivencia' else 'Criativo'

    def resumo_inventario(self):
        partes = []
        for tipo, quantidade in sorted(self.inventario.items()):
            if quantidade > 0:
                partes.append('{} x{}'.format(BLOCOS[tipo][0], quantidade))
        return ', '.join(partes) if partes else 'vazio'

    # ------------------------------- mundo --------------------------------
    def gerar_mundo(self):
        random.seed(7)
        for x in range(-RAIO_MUNDO, RAIO_MUNDO):
            for z in range(-RAIO_MUNDO, RAIO_MUNDO):
                altura = int(round(
                    1.3 * math.sin(x * 0.45) + 1.1 * math.cos(z * 0.40) + 1.4
                ))
                altura = max(0, altura)
                self.alturas[(x, z)] = altura
                self.criar_bloco((x, altura, z), 0)          # grama
                self.criar_bloco((x, altura - 1, z), 1)      # terra
                self.criar_bloco((x, altura - 2, z), 2)      # pedra

    def criar_bloco(self, posicao, tipo):
        bloco = Voxel(position=posicao, tipo=tipo)
        self.blocos.append(bloco)
        self.ocupados.add((int(posicao[0]), int(posicao[1]), int(posicao[2])))
        return bloco

    def quebrar_bloco(self, bloco):
        chave = (int(bloco.x), int(bloco.y), int(bloco.z))
        self.ocupados.discard(chave)
        if bloco in self.blocos:
            self.blocos.remove(bloco)
        if self.modo == 'sobrevivencia':
            self.inventario[bloco.tipo] = self.inventario.get(bloco.tipo, 0) + 1
        destroy(bloco)

    def raycast_alvo(self, alcance=6):
        alvo = raycast(camera.world_position, camera.forward, distance=alcance,
                       ignore=[self.jogador])
        return alvo if alvo.hit else None

    def colocar_bloco(self):
        alvo = self.raycast_alvo()
        if alvo is None or not isinstance(alvo.entity, Voxel):
            return

        destino = alvo.entity.position + alvo.normal
        chave = (round(destino.x), round(destino.y), round(destino.z))
        if chave in self.ocupados:
            return

        centro = Vec3(chave[0], chave[1], chave[2])
        if distance(self.jogador.world_position + Vec3(0, 0.9, 0), centro) < 1.6:
            return  # nao deixa colocar bloco dentro do jogador

        if self.modo == 'sobrevivencia':
            disponiveis = self.inventario.get(self.tipo_bloco, 0)
            if disponiveis <= 0:
                self.avisar('Sem {} no inventario'.format(BLOCOS[self.tipo_bloco][0]))
                return
            self.inventario[self.tipo_bloco] = disponiveis - 1

        self.criar_bloco(chave, self.tipo_bloco)

    def acao_principal(self):
        if self.recarga_ataque > 0:
            return
        self.recarga_ataque = 0.25

        alvo = self.raycast_alvo()
        if alvo is None:
            return

        zumbi = getattr(alvo.entity, 'zumbi', None)
        if zumbi is not None:
            if distance(self.jogador.world_position, zumbi.world_position) <= 4.5:
                zumbi.levar_dano(50)
            return

        if isinstance(alvo.entity, Voxel):
            self.quebrar_bloco(alvo.entity)

    # ------------------------------ partidas ------------------------------
    def iniciar(self, modo):
        if self.estado == 'jogando':
            return

        self.limpar_mundo()
        self.modo = modo
        self.estado = 'jogando'

        self.vida = self.vida_max
        self.inventario = {}
        self.tipo_bloco = 0
        self.distancia_queda = 0.0
        self.voando = False
        self.recarga_ataque = 0.0
        self.timer_zumbi = 0.0
        self.ciclo = 0.30
        self.dia = 1

        self.limpar_interface()
        self.gerar_mundo()

        altura = self.alturas.get((0, 0), 0)
        self.jogador = FirstPersonController(
            position=(0.5, altura + 2, 0.5), height=1.8, speed=6
        )
        self.jogador.cursor.color = color.rgb32(235, 235, 235)
        self.ultimo_y = self.jogador.y

        mouse.locked = True
        mouse.visible = False

        self.construir_hud()
        self.atualizar_ceu()
        self.atualizar_hud()

    def limpar_mundo(self):
        if self.jogador:
            cursor = getattr(self.jogador, 'cursor', None)
            destroy(self.jogador)
            self.jogador = None
            if cursor:
                destroy(cursor)

        for bloco in self.blocos:
            destroy(bloco)
        self.blocos.clear()
        self.ocupados.clear()

        for zumbi in self.zumbis:
            destroy(zumbi)
        self.zumbis.clear()

        self.alturas.clear()

    def voltar_menu(self):
        self.estado = 'menu'
        self.limpar_mundo()
        mouse.locked = False
        self.limpar_interface()
        self.construir_menu()

    def morrer(self):
        self.estado = 'morto'
        dia = self.dia
        self.limpar_mundo()
        mouse.locked = False
        self.construir_menu(aviso='Voce morreu no dia {}!'.format(dia))
        self.estado = 'menu'

    # -------------------------------- dia/noite ---------------------------
    @staticmethod
    def interpolar_cor(chaves, t):
        for i in range(len(chaves) - 1):
            t0, c0 = chaves[i]
            t1, c1 = chaves[i + 1]
            if t0 <= t <= t1:
                fator = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                return color.rgba(
                    c0[0] + (c1[0] - c0[0]) * fator,
                    c0[1] + (c1[1] - c0[1]) * fator,
                    c0[2] + (c1[2] - c0[2]) * fator,
                    1.0
                )
        return chaves[0][1]

    @staticmethod
    def interpolar_valor(chaves, t):
        for i in range(len(chaves) - 1):
            t0, v0 = chaves[i]
            t1, v1 = chaves[i + 1]
            if t0 <= t <= t1:
                fator = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                return v0 + (v1 - v0) * fator
        return chaves[0][1]

    def eh_noite(self):
        return self.ciclo >= 0.79 or self.ciclo < 0.25

    def atualizar_ceu(self):
        camera.background_color = self.interpolar_cor(CEU, self.ciclo)
        brilho = self.interpolar_valor(LUZ, self.ciclo)
        self.sol.color = color.rgba(brilho, brilho * 0.97, brilho * 0.92, 1)
        ambiente = 0.30 + 0.45 * brilho
        self.luz_ambiente.color = color.rgba(ambiente, ambiente, ambiente * 1.05, 1)

        # Escurece a tela a noite (funciona em qualquer versao do Ursina)
        camada = getattr(self, 'camada_noite', None)
        if camada is not None:
            escuridao = 0.45 * (1 - brilho)
            camada.enabled = escuridao > 0.02
            if camada.enabled:
                camada.color = color.rgba(4, 6, 20, escuridao)

    # --------------------------------- loop -------------------------------
    def update(self):
        if self.estado != 'jogando' or self.jogador is None:
            return

        dt = time.dt
        self.recarga_ataque = max(0.0, self.recarga_ataque - dt)

        self.ciclo += dt / DURACAO_DIA
        if self.ciclo >= 1.0:
            self.ciclo -= 1.0
            self.dia += 1

        self.atualizar_ceu()
        self.atualizar_hud()
        self.controlar_voo(dt)
        self.verificar_queda()
        self.controlar_zumbis(dt)

        if self.jogador and self.jogador.y < -25:
            if self.modo == 'sobrevivencia':
                self.dano_jogador(1000)
            else:
                self.jogador.position = Vec3(0.5, self.alturas.get((0, 0), 0) + 3, 0.5)
                self.jogador.air_time = 0
                self.ultimo_y = self.jogador.y

    def controlar_voo(self, dt):
        if self.modo == 'criativo' and self.voando and self.jogador:
            subir = held_keys['space'] - held_keys['left shift']
            self.jogador.y += subir * 6 * dt

    def verificar_queda(self):
        if self.modo != 'sobrevivencia' or self.voando or not self.jogador:
            self.distancia_queda = 0.0
            if self.jogador:
                self.ultimo_y = self.jogador.y
            return

        delta = self.jogador.y - self.ultimo_y
        if delta < -0.01:
            self.distancia_queda += -delta
        else:
            if self.distancia_queda > DANO_QUEDA_MIN:
                dano = int((self.distancia_queda - DANO_QUEDA_MIN) * 8)
                self.dano_jogador(max(5, dano))
            self.distancia_queda = 0.0
        self.ultimo_y = self.jogador.y

    def dano_jogador(self, dano):
        if self.estado != 'jogando' or self.modo != 'sobrevivencia':
            return
        self.vida -= dano
        if self.vida <= 0:
            self.vida = 0
            self.morrer()

    def controlar_zumbis(self, dt):
        for zumbi in list(self.zumbis):
            if not zumbi.vivo:
                self.zumbis.remove(zumbi)
                destroy(zumbi)

        if self.modo != 'sobrevivencia' or not self.jogador:
            return

        if self.eh_noite():
            self.timer_zumbi -= dt
            if self.timer_zumbi <= 0 and len(self.zumbis) < MAX_ZUMBIS:
                self.timer_zumbi = INTERVALO_ZUMBI
                self.nascer_zumbi()

    def nascer_zumbi(self):
        angulo = random.uniform(0, math.tau)
        distancia = random.uniform(6.0, 9.0)
        px = self.jogador.x + math.cos(angulo) * distancia
        pz = self.jogador.z + math.sin(angulo) * distancia

        raio = raycast(Vec3(px, 40, pz), Vec3(0, -1, 0), distance=80,
                       ignore=[self.jogador])
        if not raio.hit:
            return

        self.zumbis.append(Zumbi(position=(px, raio.world_point.y, pz)))

    # -------------------------------- entrada -----------------------------
    def alternar_voo(self):
        if not self.jogador:
            return
        self.voando = not self.voando
        self.jogador.gravity = 0 if self.voando else 1
        self.avisar('Voo ' + ('ativado' if self.voando else 'desativado'))

    def entrada(self, key):
        if self.estado != 'jogando':
            if key == 'escape':
                application.quit()
            return

        if key == 'escape':
            self.voltar_menu()
        elif key in ('1', '2', '3', '4'):
            self.tipo_bloco = int(key) - 1
        elif key == 'f' and self.modo == 'criativo':
            self.alternar_voo()
        elif key == 'left mouse down':
            self.acao_principal()
        elif key == 'right mouse down':
            self.colocar_bloco()


# ---------------------------------------------------------------------------
# Inicializacao
# ---------------------------------------------------------------------------
app = Ursina(title='Minecraft Py', borderless=False, fullscreen=False, vsync=True)
window.color = color.rgb32(18, 22, 38)

jogo = Jogo()


def input(key):
    """Repassa as teclas para o gerenciador do jogo."""
    jogo.entrada(key)


app.run()
