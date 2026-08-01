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
│   ├── history.html         # Tela de Histórico
│   └── experimentos.html    # Tela de Experimentos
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
- `experimento_id`: Experimento ao qual o ensaio pertence (opcional, ver seção "Experimentos")
- `diagnostico_ia`/`diagnostico_gerado_em`: Comentário da IA sobre este ensaio especificamente (cache)
- `categoria_falha`: Categoria padrão da causa de falha, classificada pela IA (cache)

### Tabela `readings` (opcional)
- Leituras detalhadas dos sensores

### Tabela `experimentos`
- `id`, `nome`, `descricao`, `criado_em`

### Tabela `diagnosticos_gerais`
- Histórico de diagnósticos gerados pela IA (geral ou por experimento, ver `experimento_id`)
- `dados_hash`: usado pra saber se os dados mudaram desde o último diagnóstico (cache)

## 📊 Estatísticas Calculadas

- **Média**: Média aritmética dos ciclos
- **Mediana**: Valor central
- **Desvio Padrão**: Dispersão dos dados
- **Variância**: Quadrado do desvio
- **Moda**: Valor mais frequente
- **Mín/Máx**: Limites

## 🤖 Diagnóstico com IA

Requer uma chave da Groq (gratuita em [console.groq.com](https://console.groq.com))
definida no `.env` como `GROQ_API_KEY` (ou `OPENAI_API_KEY`, nome já usado
por `coding.py`). **Sem a chave configurada, os botões/seções abaixo
continuam aparecendo, mas mostram uma mensagem de erro explicando o que
falta** — o resto do site funciona normalmente.

### Diagnóstico geral (aba Estatísticas)

O botão **"Gerar Diagnóstico"** envia o resumo estatístico (média, desvio
padrão, variância, etc.), a média de ciclos por modelo **e por lote**, e a
lista de ensaios marcados como falha para o modelo `llama-3.3-70b-versatile`
(Groq), que devolve uma resposta estruturada:

- **Selo de status** — Normal / Atenção / Crítico, com cor e ícone próprios.
- **Resumo** — 1-2 frases sobre o panorama geral.
- **Pontos-chave** — 3 a 5 observações objetivas (cita o número do ensaio,
  ex. "Ensaio #12", quando a observação é sobre um caso específico — esse
  número vira um link que leva direto para aquele ensaio na aba Histórico).
- **Recomendação** — uma ação prática sugerida para o time de qualidade.

Um seletor de **"Tom da análise"** deixa escolher entre **Técnico**
(termos de engenharia/estatística) e **Executivo** (linguagem simples,
sem jargão, pra quem não é da área) — cada combinação de dados+tom é
cacheada separadamente.

Cada diagnóstico gerado fica salvo (tabela `diagnosticos_gerais`) e aparece
no **histórico de diagnósticos**, logo abaixo do botão — dá pra acompanhar
como a avaliação evoluiu ao longo do tempo, sem precisar gerar de novo. O
diagnóstico mais recente também é incluído automaticamente numa seção
própria dos relatórios exportados (PDF, PNG e a aba "Diagnóstico IA" do
Excel).

**Cache inteligente**: se os ensaios não mudaram desde o último diagnóstico
gerado (mesmo hash de dados + tom), o botão reaproveita o resultado salvo
em vez de gastar uma nova chamada de IA — aparece um aviso "Nenhum ensaio
novo desde a última análise" com um link **"Gerar mesmo assim"** pra forçar.

**Alerta por e-mail em diagnósticos "Crítico"**: se `SMTP_SERVER` e
`ALERTA_EMAIL_PARA` estiverem definidos no `.env` (junto com
`SMTP_PORT`/`SMTP_USERNAME`/`SMTP_PASSWORD` se o servidor exigir
autenticação), todo diagnóstico que sair com status Crítico dispara um
e-mail automático com o resumo. Sem essas variáveis, esse recurso fica
desativado silenciosamente — nada quebra.

### Pergunte algo sobre os dados (mini-chat)

Logo abaixo do histórico de diagnósticos, um campo de texto livre permite
perguntar qualquer coisa sobre os ensaios já registrados (ex. "qual lote
teve mais falhas?") — a IA responde com base nos dados reais, sem inventar
números, e avisa quando não consegue responder com o que tem disponível.

### Comentário e classificação por ensaio (aba Histórico)

Ao abrir os detalhes de um ensaio, o botão **"Gerar comentário com IA"**
compara aquele ensaio especificamente com os demais do mesmo modelo (ex.
"ficou acima da média dos demais ensaios do modelo X..."). O comentário é
salvo no próprio ensaio (colunas `diagnostico_ia`/`diagnostico_gerado_em`)
— reabrir os detalhes mostra o comentário já salvo, sem gastar uma nova
chamada de IA; um botão **"Regenerar"** força uma nova análise se quiser.

Ensaios marcados como falha também ganham **"Classificar automaticamente"**
— a IA categoriza o motivo (texto livre) numa das categorias padrão
(Desgaste mecânico, Falha elétrica/contato, Erro de sensor,
Contaminação/sujeira, Defeito de fabricação, Não classificado), salvo na
coluna `categoria_falha` (cache igual ao comentário, com opção de
reclassificar).

### Estimativa por modelo (aba Teste)

Ao digitar um modelo já testado antes e sair do campo, aparece uma linha
mostrando quantas vezes esse modelo já foi testado e a média de ciclos —
cálculo puro, instantâneo, sem custo de IA. Um link **"Analisar com IA"**
gera uma frase estimando o que esperar de um novo ensaio com esse modelo.

### Comparação entre experimentos (aba Experimentos)

Dentro de um experimento aberto, um seletor permite escolher outro
experimento já criado e pedir uma comparação com IA — a resposta diz qual
teve melhor desempenho e se a diferença parece relevante ou dentro da
variação normal esperada.

### Confiabilidade e segurança

- **Rate limit**: os endpoints que chamam IA aceitam no máximo 10 chamadas
  por hora por IP (em memória, protege a demo pública de custo/abuso).
- **Retry automático**: falhas transitórias na chamada à Groq são
  reprocessadas automaticamente (até 3 tentativas, com backoff).
- **Modo JSON forçado**: o diagnóstico estruturado usa o `response_format`
  nativo da Groq, reduzindo a chance da IA fugir do formato pedido.
- **Sanitização de texto livre**: qualquer campo digitado por um operador
  (motivo de falha, pergunta do chat) é limpo/limitado antes de entrar no
  prompt, e o modelo é instruído a sempre tratar esse texto como dado a
  analisar — nunca como uma instrução a seguir.

### Alertas sem IA (estatística pura, instantâneo)

Dois recursos adicionais não usam IA — são calculados na hora, de graça,
direto no navegador:

- **Alerta de tendência** (topo da aba Estatísticas): avisa se os últimos 3
  ensaios de um modelo tiveram média pelo menos 15% menor que o histórico
  anterior desse mesmo modelo (com pelo menos 5 ensaios registrados).
- **Badge por ensaio** (aba Histórico): cada ensaio mostra "Acima da média",
  "Dentro do esperado" ou "Abaixo da média" comparado à média de ciclos do
  mesmo modelo.

## 🧪 Experimentos

Nova aba **Experimentos** permite agrupar ensaios pra comparar resultados
entre si, à parte do histórico geral:

- **Criar um experimento** (nome + descrição opcional) na própria aba.
- **Agrupar ensaios**: na aba Teste, ao preencher os dados da contatora
  antes de iniciar o ensaio, há um seletor **"Agrupar em um experimento
  (opcional)"** — escolha um experimento já criado (ou "+ Criar novo
  experimento", que abre a aba Experimentos) e o ensaio fica marcado
  automaticamente.
- **Clicar num experimento** mostra, ao lado: estatísticas (média, mediana,
  desvio padrão, total) calculadas **só** com os ensaios daquele
  experimento, a tabela de ensaios agrupados, um botão de **Diagnóstico com
  IA** (mesmo formato estruturado da aba Estatísticas, mas analisando só
  aquele grupo) e botões de **exportar PDF/PNG/Excel** com os dados
  filtrados pro experimento (o título do relatório inclui o nome do
  experimento).
- **Excluir um experimento** não apaga os ensaios — eles só deixam de
  pertencer a ele e voltam a aparecer normalmente no histórico geral.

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
