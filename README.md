# BreakTest — Jig de Teste Automatizado para Contatoras de Potência

Sistema completo para ensaios destrutivos em contatoras de potência AC, utilizando Raspberry Pi 3B com banco de dados SQLite local.

## 🌐 Demo ao vivo

**[Acesse a demonstração aqui](#)** _(link será preenchido após o deploy)_

A demo roda em **modo simulação** (`CONTATORA_BUILTIN_CYCLE=1`) — sem Raspberry Pi nem hardware
real conectado, o próprio servidor gera os ciclos de teste, então dá pra clicar em
"Iniciar Ensaio" e ver o sistema completo funcionando (contagem de ciclos, histórico,
estatísticas e exportação de relatório em PDF/PNG) direto do navegador. Em produção real
(com a Raspberry Pi física), o mesmo código roda em **modo hardware**, lendo os ciclos de
verdade do relé/sensores — ver seção "Como Usar" abaixo.

Pra rodar essa mesma demo localmente:
```bash
pip install -r requirements.txt
CONTATORA_BUILTIN_CYCLE=1 python app.py
# ou no Windows (PowerShell): $env:CONTATORA_BUILTIN_CYCLE=1; python app.py
```

## 🎯 Objetivo

Determinar o número de ciclos até a primeira falha em contatoras de potência, garantindo a qualidade do lote através de testes de amostras.

## 🏗️ Arquitetura

```
┌─────────────────┐         ┌──────────────────┐
│   NAVEGADOR     │◄───────►│   SITE FLASK     │
│   (Dashboard)   │  HTTP   │   (Python)       │
└─────────────────┘         └────────┬─────────┘
                                     │
                                     │ SQLite
                                     ▼
                              ┌──────────────┐
                              │  contatora   │
                              │  _tests.db   │
                              └──────┬───────┘
                                     │
                                     │ Leitura
                                     ▼
                              ┌──────────────┐
                              │  RASPBERRY   │
                              │   PI 3B      │
                              │  (Python)    │
                              └──────┬───────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
               ┌────────┐      ┌─────────┐      ┌────────┐
               │  RELÉ  │      │  LEDS   │      │  LCD   │
               │        │      │ BUZZER  │      │        │
               └────────┘      └─────────┘      └────────┘
```

## 📁 Estrutura do Projeto

```
contatora_test_jig/
├── app.py                    # Site Flask (Backend + Frontend)
├── contatora_tests.db        # Banco SQLite (criado automaticamente)
├── templates/                # HTML das páginas
│   ├── base.html
│   ├── index.html           # Tela de Teste
│   ├── dashboard.html       # Tela de Estatísticas
│   └── history.html         # Tela de Histórico
├── static/                   # CSS, JS, relatórios
│   ├── css/style.css
│   ├── js/app.js
│   └── reports/             # PDFs e PNGs gerados
├── hardware/                 # Código da Raspberry Pi
│   ├── raspberry_pi.py      # Controle do hardware
│   └── INSTALACAO.md        # Guia de instalação
└── README.md
```

## 🚀 Como Usar

### 1. Instalar na Raspberry Pi

Siga as instruções em `hardware/INSTALACAO.md`

Resumo rápido:
```bash
# Instalar dependências
sudo apt install python3-pip python3-venv
pip install flask matplotlib reportlab RPi.GPIO smbus2

# Executar site
python app.py

# Executar hardware (em outro terminal)
sudo python hardware/raspberry_pi.py
```

### 2. Acessar o Sistema

Abra no navegador: `http://[IP_DA_RASPBERRY]:5000`

### 3. Realizar um Teste

1. **Aba "Teste"**: Preencha modelo e lote da contatora
2. Clique em **"Iniciar Ensaio"**
3. O sistema começa a acionar o relé automaticamente
4. Acompanhe os ciclos em tempo real
5. O teste para quando:
   - Você clicar "Parar e Salvar"
   - Ocorrer uma falha (detectada pelos sensores)
   - Atingir limite máximo de ciclos

### 4. Analisar Resultados

- **Estatísticas**: Média, mediana, desvio padrão, variância
- **Histórico**: Lista completa de todos os ensaios
- **Exportação**: Relatórios em PDF ou PNG

## ⚡ Lógica do Ciclo

O sistema conta **1 ciclo completo** quando:

1. Relé é **ligado** (ativa contatora)
2. Aguarda tempo de acionamento (50ms)
3. Relé é **desligado** (desativa contatora)
4. Aguarda tempo de desacionamento (50ms)
5. **Incrementa contador**

Isso garante que só conta quando a contatora realmente completa uma operação.

## 🔌 Hardware Necessário

- Raspberry Pi 3B
- Relé de Estado Sólido (SSR) ou Mecânico
- 2x Sensores de Corrente ACS712 (ou similares)
- Display LCD 16x2 I2C
- LEDs (Verde/Vermelho) + Buzzer
- Botoeiras (opcional - pode ser controlado só pelo site)

## 🗄️ Banco de Dados

### Tabela `tests`
- `id`: Identificador único
- `modelo`: Modelo da contatora
- `lote`: Número do lote
- `cycles`: Ciclos realizados
- `status`: pending/running/completed/stopped/failed
- `start_time/end_time`: Timestamps
- `error_message`: Descrição de falhas

### Tabela `readings` (opcional)
- Leituras detalhadas dos sensores

## 📊 Estatísticas Calculadas

- **Média**: Média aritmética dos ciclos
- **Mediana**: Valor central
- **Desvio Padrão**: Dispersão dos dados
- **Variância**: Quadrado do desvio
- **Moda**: Valor mais frequente
- **Mín/Máx**: Limites

## 🤖 Diagnóstico com IA

Na aba **Estatísticas**, o botão **"Gerar Diagnóstico"** envia o resumo
estatístico (média, desvio padrão, variância, etc.), a média de ciclos por
modelo e a lista de ensaios marcados como falha para um modelo de linguagem
(Groq, `llama-3.3-70b-versatile`), que devolve um parágrafo técnico em
português apontando: se o desempenho geral é consistente ou irregular, se
algum modelo se destaca (pra melhor ou pra pior), possíveis causas das
falhas registradas e uma recomendação prática para o time de qualidade.

Requer uma chave da Groq (gratuita em [console.groq.com](https://console.groq.com))
definida no `.env` como `GROQ_API_KEY` (ou `OPENAI_API_KEY`, nome já usado
por `coding.py`). **Sem a chave configurada, o botão continua aparecendo,
mas mostra uma mensagem de erro explicando o que falta** — o resto do site
funciona normalmente.

## 🛡️ Vantagens vs ESP32+Firebase

| Característica | ESP32+Firebase | Raspberry+SQLite |
|---------------|----------------|------------------|
| Internet | Obrigatória | Não necessária |
| Latência | Alta (nuvem) | Baixa (local) |
| Custo | Firebase pago | Gratuito |
| Processamento | Limitado | 4 núcleos |
| Armazenamento | Nuvem | Local/Backup |
| Interface | Apenas LCD | LCD + Site Web |

## 🔧 Personalização

### Ajustar tempo de ciclo
Edite `hardware/raspberry_pi.py`:
```python
TEMPO_CICLO = 0.05  # 50ms - altere conforme necessidade
```

### Mudar pinos GPIO
Edite as constantes no início de `raspberry_pi.py`:
```python
RELE_PIN = 4        # Altere para seu pino
LED_VERDE_PIN = 27  # Altere para seu pino
```

### Adicionar mais sensores
Adapte a função `ler_sensores()` para usar ADC (MCP3008, ADS1115, etc.)

## 📄 Licença

Projeto acadêmico/Industrial - Consulte sua instituição.

## 👥 Autor

Projeto de Mecatrônica - Sistema de Teste de Contatoras
