# Instalação na Raspberry Pi 3B

## 1. Preparar a Raspberry Pi

```bash
# Atualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar Python e dependências
sudo apt install python3-pip python3-venv i2c-tools -y

# Habilitar I2C (para o LCD)
sudo raspi-config
# Vá em: Interface Options > I2C > Enable
```

## 2. Instalar Bibliotecas Python

```bash
# Criar ambiente virtual
python3 -m venv ~/venv_jig
source ~/venv_jig/bin/activate

# Instalar dependências
pip install RPi.GPIO
pip install smbus2  # Para LCD I2C
```

## 3. Configurar o Projeto

```bash
# Criar pasta do projeto
mkdir -p ~/contatora_test_jig
cd ~/contatora_test_jig

# Copiar os arquivos:
# - hardware/raspberry_pi.py -> ~/contatora_test_jig/
# - O site Flask (app.py, templates/, static/) -> ~/contatora_test_jig/

# Dar permissão de execução
chmod +x raspberry_pi.py
```

## 4. Conexões de Hardware (GPIO)

| Componente | GPIO | Pin Físico | Função |
|------------|------|------------|--------|
| Relé | GPIO4 | Pin 7 | Controle ON/OFF |
| Buzzer | GPIO25 | Pin 22 | Beep início/fim |
| LED Verde | GPIO27 | Pin 13 | Status rodando |
| LED Vermelho | GPIO26 | Pin 37 | Status parado |
| Sensor 1 | GPIO23 | Pin 16 | Contato fechado |
| Sensor 2 | GPIO24 | Pin 18 | Contato aberto |
| LCD SDA | GPIO2 | Pin 3 | I2C Data |
| LCD SCL | GPIO3 | Pin 5 | I2C Clock |

**Nota:** O relé é "ativo baixo" (LOW = ligado, HIGH = desligado)

## 5. Testar LCD (opcional)

```bash
# Verificar se LCD está detectado
sudo i2cdetect -y 1
# Deve aparecer 27 ou 3F
```

## 6. Executar

### Terminal 1 - Site Flask:
```bash
cd ~/contatora_test_jig
source ~/venv_jig/bin/activate
python app.py
```

### Terminal 2 - Hardware Raspberry Pi:
```bash
cd ~/contatora_test_jig
source ~/venv_jig/bin/activate
sudo python hardware/raspberry_pi.py
```

**Importante:** O código GPIO precisa rodar com `sudo`

## 7. Inicialização Automática (opcional)

Criar serviço systemd para iniciar automaticamente:

```bash
sudo nano /etc/systemd/system/jig-hardware.service
```

Conteúdo:
```ini
[Unit]
Description=Jig Hardware Controller
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/contatora_test_jig
Environment="PATH=/home/pi/venv_jig/bin"
ExecStart=/home/pi/venv_jig/bin/python /home/pi/contatora_test_jig/hardware/raspberry_pi.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Ativar:
```bash
sudo systemctl enable jig-hardware.service
sudo systemctl start jig-hardware.service
```

## Como Funciona

1. **Site Flask** roda na porta 5000 e salva dados no SQLite
2. **Raspberry Pi** lê o banco SQLite a cada 100ms
3. Quando detecta `status='running'`, inicia o ciclo de teste
4. **Ciclo:** Liga relé (50ms) → Desliga relé (50ms) → Conta 1 ciclo
5. Atualiza o banco com a contagem de ciclos
6. Quando o site para o teste, Raspberry detecta e finaliza

## Diferenças do ESP32

| ESP32 + Firebase | Raspberry Pi + SQLite |
|------------------|----------------------|
| WiFi obrigatório | Funciona sem internet |
| Firebase na nuvem | Banco local SQLite |
| Código C++ | Código Python |
| Loop único | Multi-threading |
| 1 núcleo | 4 núcleos |

## Solução de Problemas

**Erro "No module named RPi.GPIO":**
```bash
sudo apt install python3-rpi.gpio
# ou
pip install RPi.GPIO
```

**Erro de permissão:**
```bash
# Sempre execute com sudo
sudo python hardware/raspberry_pi.py
```

**LCD não funciona:**
```bash
# Verificar endereço I2C
sudo i2cdetect -y 1
# Se aparecer 3F em vez de 27, altere LCD_I2C_ADDR no código
```

**Banco não encontrado:**
```bash
# Verifique o caminho em DB_PATH no código
# Deve apontar para onde o app.py cria o contatora_tests.db
```
