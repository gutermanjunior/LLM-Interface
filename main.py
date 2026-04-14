#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
Instrumento de Caracterização: TUI LLM Speed Lab (Modo Arena)
Arquivo: main.py
===============================================================================

Descrição:
    Aparato de telemetria e caracterização de Large Language Models (LLMs) via 
    interface de terminal (TUI). O script implementa requisições assíncronas 
    para múltiplos provedores, extraindo e monitorando em tempo real:
    - Time to First Token (TTFT) em milissegundos.
    - Taxa de transferência de inferência (Tokens por segundo).
    - Latência de rede (Ping simulado).
    - Uso termo-visual da janela de contexto.

Autor(es):     Guterman Junior
Data:          14 de Abril de 2026
Versão:        0.1.0-alpha
Licença:       MIT

Dependências:
    - textual==0.52.1
    - litellm==1.31.1
    - tiktoken==0.7.0
    - python-dotenv==1.0.1
    - asyncio

Notas de Versão (Changelog):
    - 0.1.0-alpha (14/04/2026): Primeira montagem do setup experimental. 
      Integração do modo arena com Textual, telemetria, barra de contexto 
      reativa e logging global de erros.

===============================================================================
"""

# --- PATCH DE COMPATIBILIDADE PARA PYTHON 3.13+ ---
import sys
from types import ModuleType

if 'imghdr' not in sys.modules:
    imghdr_mock = ModuleType('imghdr')
    imghdr_mock.what = lambda file, h=None: None
    sys.modules['imghdr'] = imghdr_mock
# --------------------------------------------------

import os
import time
import json
import asyncio
import logging
from datetime import datetime
from dotenv import load_dotenv

import litellm
import tiktoken

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, ScrollableContainer, Container
from textual.widgets import Header, Footer, SelectionList, Input, Markdown, Label, ProgressBar, Sparkline
from textual.widgets.selection_list import Selection
from textual import work
from textual.reactive import reactive

load_dotenv()

# ==========================================
# CONFIGURAÇÃO DE LOGGING GLOBAL
# ==========================================
# Cria um arquivo silencioso na mesma pasta para capturar travamentos
logging.basicConfig(
    filename='arena_debug.log',
    filemode='a', # 'a' de append: não apaga os erros antigos, apenas adiciona no final
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.ERROR # Só vai registrar coisas graves, ignorando avisos bobos
)

# Configuração de limites de contexto e preços (Simplificado para o Lab)
MODEL_DATA = {
    "Gemini 1.5 Flash": {"id": "gemini/gemini-1.5-flash", "ctx": 1048576, "cost_1k": 0.000075},
    "GPT-4o": {"id": "gpt-4o", "ctx": 128000, "cost_1k": 0.005},
    "Claude 3.5 Sonnet": {"id": "claude-3-5-sonnet-20240620", "ctx": 200000, "cost_1k": 0.003},
    "DeepSeek Chat": {"id": "deepseek/deepseek-chat", "ctx": 64000, "cost_1k": 0.0001}
}

class ArenaColumn(Vertical):
    """Uma coluna individual para um modelo na arena, com telemetria avançada."""
    
    ttft = reactive(0.0)
    speed = reactive(0.0)
    tokens = reactive(0)
    cost = reactive(0.0)
    ping = reactive(0)
    context_pct = reactive(0.0)

    def __init__(self, model_display_name: str, **kwargs):
        super().__init__(**kwargs)
        self.display_name = model_display_name
        self.config = MODEL_DATA[model_display_name]
        self.encoder = tiktoken.get_encoding("cl100k_base")
        self.speed_history = []
        self.is_generating = False

    def compose(self) -> ComposeResult:
        # Título do Modelo
        yield Label(f"🤖 [b]{self.display_name}[/b]", classes="model-header")
        
        # Área do Chat
        with ScrollableContainer(classes="chat-scroll"):
            yield Markdown(id="md-display")
        
        # Painel de Telemetria (Infraestrutura)
        with Vertical(classes="telemetry-box"):
            # Linha 1: Velocidade Instantânea e Sparkline
            with Horizontal(classes="stat-line"):
                yield Label("VELOCIDADE:", classes="stat-label")
                yield Label("-- tok/s", id="lbl-speed", classes="stat-value")
            yield Sparkline([], id="speed-graph")
            
            # Linha 2: Latência de Rede (Ping) e Custo USD
            with Horizontal(classes="stat-line"):
                yield Label(f"LATÊNCIA: [b]-- ms[/b]", id="lbl-ping")
                yield Label(f"CUSTO: [b]$ 0.0000[/b]", id="lbl-cost")

            # Linha 3: Janela de Contexto (A Escala de Temperatura)
            yield Label("JANELA DE CONTEXTO:", classes="stat-label-small")
            #ProgressBar total é 100 por padrão, show_percentage=True é o padrão
            yield ProgressBar(total=100, show_percentage=True, id="ctx-bar")
            yield Label("0 / 0 tokens", id="lbl-ctx-details", classes="stat-label-small")

    # --- Observadores Reativos (Data Binding) ---
    def watch_speed(self, val):
        self.query_one("#lbl-speed").update(f"{val:.1f} tok/s")
        # Atualiza Sparkline
        self.speed_history.append(val)
        if len(self.speed_history) > 20: self.speed_history.pop(0)
        self.query_one("#speed-graph").data = self.speed_history

    def watch_ping(self, val): self.query_one("#lbl-ping").update(f"LATÊNCIA: [b]{val} ms[/b]")
    def watch_cost(self, val): self.query_one("#lbl-cost").update(f"CUSTO: [b]$ {val:.4f}[/b]")
    
    def watch_context_pct(self, val):
        # 1. Atualiza o progresso da barra
        self.query_one("#ctx-bar").progress = val
        
        # 2. APLICA A ESCALA DE COR DE TEMPERATURA
        bar_widget = self.query_one("#ctx-bar")
        if val <= 30: bar_widget.color = "cyan"     # Frio
        elif val <= 60: bar_widget.color = "green"   # Ótimo
        elif val <= 80: bar_widget.color = "yellow"  # Alerta
        elif val <= 95: bar_widget.color = "orange"  # Crítico
        else: bar_widget.color = "red"                # Máximo

    # --- Lógica de Medição ---
    async def run_network_monitor(self):
        """Monitora a latência de rede simulada para o provedor."""
        while self.is_generating:
            start = time.perf_counter()
            try:
                # Simula um ping rápido abrindo e fechando conexão com DNS do Google
                reader, writer = await asyncio.open_connection('8.8.8.8', 53)
                writer.close()
                await writer.wait_closed()
                
                # Cálculo da latência em milissegundos
                self.ping = int((time.perf_counter() - start) * 1000)
                
            except Exception as e:
                # Em caso de falha (rede caída, timeout), zeramos o indicador
                self.ping = 0
                # Registra apenas a mensagem de erro no log para não gerar arquivos gigantes
                logging.error(f"Falha na telemetria de rede ({self.display_name}): {str(e)}")
            
            # Intervalo entre as medições de latência
            await asyncio.sleep(1)

    async def run_stream(self, prompt, messages, temp):
        self.is_generating = True
        # Inicia monitor de rede em paralelo
        asyncio.create_task(self.run_network_monitor())
        
        start_time = time.perf_counter()
        first_token_time = None
        full_text = ""

        try:
            response = await litellm.acompletion(
                model=self.config["id"],
                messages=messages,
                stream=True,
                temperature=temp
            )
            
            async for chunk in response:
                content = chunk.choices[0].delta.content or ""
                if content:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()
                        self.ttft = first_token_time - start_time
                    
                    full_text += content
                    current_tokens = len(self.encoder.encode(full_text))
                    self.tokens = current_tokens
                    
                    # Atualiza Contexto
                    self.context_pct = (current_tokens / self.config["ctx"]) * 100
                    self.query_one("#lbl-ctx-details").update(f"{current_tokens} / {self.config['ctx']} tokens")

                    # Atualiza Custo
                    self.cost = (current_tokens / 1000) * self.config["cost_1k"]

                    # Atualiza Velocidade
                    elapsed = time.perf_counter() - first_token_time
                    if elapsed > 0: self.speed = self.tokens / elapsed
                    
                    self.query_one("#md-display").update(full_text)
                    self.query_one(".chat-scroll").scroll_end(animate=False)

        except Exception as e:
            # Mostra uma mensagem curta na interface para você saber que falhou
            self.query_one("#md-display").update(f"❌ Erro de API (veja o log)")
            # Salva o erro completo com todo o rastro (traceback) no arquivo
            logging.exception(f"Erro fatal ao gerar stream no modelo {self.config['id']}")
        finally:
            self.is_generating = False

# ==========================================
# APP PRINCIPAL (Arena Floor)
# ==========================================
class AdvancedArenaApp(App):
    CSS = """
    #arena-floor { layout: horizontal; height: 1fr; background: $surface; }
    ArenaColumn { width: 1fr; border-right: tall $background; background: $panel; }
    
    .model-header { 
        width: 100%; text-align: center; background: $primary; color: white; 
        text-style: bold; padding: 1; 
    }
    
    .telemetry-box { 
        height: auto; border-top: solid $primary; padding: 1; background: $surface;
    }
    
    .stat-line { height: 1; margin-bottom: 1; }
    .stat-label { width: 15; color: $text-muted; }
    .stat-value { color: $secondary; text-style: bold; }
    .stat-label-small { 
        text-style: italic;    /* Em vez de diminuir, usamos itálico */
        color: $text-disabled; /* A cor fosca já dá a hierarquia visual necessária */
    }
    
    #speed-graph { color: $success; height: 3; margin: 1 0; }
    #ctx-bar { margin: 1 0; }
    
    #sidebar { width: 30; dock: left; background: $background; border-right: solid $primary; padding: 1; }
    #prompt-area { height: auto; dock: bottom; border-top: wide $primary; }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="sidebar"):
                yield Label("🏟️ ARENA SELECTION")
                yield SelectionList[str](*[Selection(k, k, True) for k in MODEL_DATA.keys()], id="model-list")
                yield Label("\n🌡️ TEMPERATURE")
                yield Input("0.7", id="temp-in")
            
            with Vertical():
                with Horizontal(id="arena-floor"):
                    yield Label("Selecione modelos e envie um prompt...", id="empty-msg")
                
                with Container(id="prompt-area"):
                    yield Input(placeholder="Desafie a arena com seu prompt...", id="prompt-in")
        yield Footer()

    async def on_input_submitted(self, event: Input.Submitted):
        if event.input.id != "prompt-in": return
        prompt = event.value
        selected_keys = self.query_one("#model-list").selected
        
        floor = self.query_one("#arena-floor")
        floor.remove_children()
        
        try:
            temp = float(self.query_one("#temp-in").value)
        except ValueError: temp = 0.7

        for key in selected_keys:
            col = ArenaColumn(model_display_name=key)
            await floor.mount(col)
            self.fire_model(col, prompt, temp)
        
        event.input.value = ""

    @work(group="arena_workers")
    async def fire_model(self, col: ArenaColumn, prompt: str, temp: float):
        await col.run_stream(prompt, [{"role": "user", "content": prompt}], temp)

if __name__ == "__main__":
    AdvancedArenaApp().run()