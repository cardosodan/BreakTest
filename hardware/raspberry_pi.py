#!/usr/bin/env python3
"""
Código para Raspberry Pi 3B - Jig de Teste de Contatoras
Substitui ESP32 + Firebase por SQLite local
Comunica-se com o site Flask via banco SQLite
"""

import os
import RPi.GPIO as GPIO
import sqlite3
import time
import threading
from datetime import datetime

# ==================== CONFIGURAÇÃO DE PINOS ====================
RELE_PIN = 4           # GPIO4 (Pin 7)
BUZZER_PIN = 25        # GPIO25 (Pin 22)
LED_VERDE_PIN = 27     # GPIO27 (Pin 13)
LED_VERMELHO_PIN = 26  # GPIO26 (Pin 37)
SENSOR_1_PIN = 23      # GPIO23 - Sensor contato fechado
SENSOR_2_PIN = 24      # GPIO24 - Sensor contato aberto

LCD_I2C_ADDR = 0x27
LCD_I2C_BUS = 1

# ==================== CONFIGURAÇÃO ====================
# Mesmo ficheiro que o Flask (pasta do projeto = pai de hardware/)
_HARDWARE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_HARDWARE_DIR)
DB_PATH = os.path.join(_REPO_ROOT, 'contatora_tests.db')
TEMPO_CICLO = 0.05  # 50ms igual ao ESP32

estado = {
    'rodando': False,
    'ciclos': 0,
    'teste_id': None,
    'modelo': '',
    'lote': '',
    'estado_rele': False,
    'falha_detectada': False
}

lock = threading.Lock()

# ==================== LCD I2C ====================
class LCD_I2C:
    def __init__(self, addr, bus):
        self.addr = addr
        self.bus = bus
        self.lcd = None
        try:
            import smbus
            self.lcd = smbus.SMBus(bus)
            self._init_lcd()
        except Exception as e:
            print(f"[AVISO] LCD não disponível: {e}")

    def _init_lcd(self):
        for cmd in [0x33, 0x32, 0x28, 0x0C, 0x06, 0x01]:
            self._send(cmd)
            time.sleep(0.005)

    def _send(self, data, mode=0):
        if not self.lcd:
            return
        high = mode | (data & 0xF0) | 0x08
        low = mode | ((data << 4) & 0xF0) | 0x08
        for val in [high, high & 0xFB, low, low & 0xFB]:
            self.lcd.write_byte(self.addr, val)
            time.sleep(0.0005)

    def clear(self):
        self._send(0x01)
        time.sleep(0.002)

    def set_cursor(self, row, col):
        self._send(0x80 + (row * 0x40) + col)

    def write(self, text):
        for char in text:
            self._send(ord(char), 0x01)

    def write_line(self, row, text):
        self.set_cursor(row, 0)
        self.write(text.ljust(16)[:16])

# ==================== HARDWARE ====================
def setup_gpio():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    for pin in [RELE_PIN, BUZZER_PIN, LED_VERDE_PIN, LED_VERMELHO_PIN]:
        GPIO.setup(pin, GPIO.OUT)

    GPIO.setup(SENSOR_1_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(SENSOR_2_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    # Estado inicial
    GPIO.output(RELE_PIN, GPIO.HIGH)  # Relé desligado (ativo baixo)
    GPIO.output(BUZZER_PIN, GPIO.LOW)
    GPIO.output(LED_VERDE_PIN, GPIO.LOW)
    GPIO.output(LED_VERMELHO_PIN, GPIO.HIGH)

    print("[OK] GPIO configurado")

def beep(tempo_ms):
    GPIO.output(BUZZER_PIN, GPIO.HIGH)
    time.sleep(tempo_ms / 1000)
    GPIO.output(BUZZER_PIN, GPIO.LOW)

def controlar_leds(rodando):
    GPIO.output(LED_VERDE_PIN, GPIO.HIGH if rodando else GPIO.LOW)
    GPIO.output(LED_VERMELHO_PIN, GPIO.LOW if rodando else GPIO.HIGH)

def ler_sensores():
    """Retorna (sensor_fechado, sensor_aberto)"""
    s1 = GPIO.input(SENSOR_1_PIN)
    s2 = GPIO.input(SENSOR_2_PIN)
    return s1, s2

# ==================== BANCO DE DADOS ====================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def verificar_comando():
    """Verifica no SQLite se há teste em andamento"""
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT id, modelo, lote FROM tests WHERE status='running' ORDER BY start_time DESC LIMIT 1")
        row = c.fetchone()
        conn.close()
        if row:
            return row['id'], row['modelo'], row['lote']
    except Exception as e:
        print(f"[ERRO DB] {e}")
    return None, None, None

def atualizar_ciclos(teste_id, ciclos):
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("UPDATE tests SET cycles=? WHERE id=?", (ciclos, teste_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[ERRO] {e}")

def finalizar_teste(teste_id, ciclos, status='completed'):
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute("UPDATE tests SET status=?, end_time=?, cycles=? WHERE id=?",
                  (status, datetime.now(), ciclos, teste_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[ERRO] {e}")

# ==================== THREADS ====================
def thread_ciclo():
    """Executa o ciclo de teste: Liga -> Desliga -> Conta"""
    global estado

    while True:
        with lock:
            rodando = estado['rodando']
            teste_id = estado['teste_id']

        if rodando and teste_id:
            # LIGA
            GPIO.output(RELE_PIN, GPIO.LOW)
            with lock:
                estado['estado_rele'] = True
            time.sleep(TEMPO_CICLO)

            # DESLIGA
            GPIO.output(RELE_PIN, GPIO.HIGH)
            with lock:
                estado['estado_rele'] = False
                estado['ciclos'] += 1
                ciclos = estado['ciclos']

            time.sleep(TEMPO_CICLO)

            # Um ciclo = um par ligar/desligar no relé; gravar na mesma DB que o site lê
            atualizar_ciclos(teste_id, ciclos)

            print(f"Ciclo: {ciclos}")
        else:
            time.sleep(0.01)

def thread_lcd(lcd):
    """Atualiza display"""
    while True:
        with lock:
            ciclos = estado['ciclos']
            rodando = estado['rodando']

        if lcd.lcd:
            lcd.write_line(0, f"Ciclos: {ciclos}")
            status = "Rodando" if rodando else "Parado"
            lcd.write_line(1, f"Status: {status}")

        time.sleep(0.3)

# ==================== MAIN ====================
def main():
    global estado

    print("="*50)
    print("JIG TESTE - Raspberry Pi 3B + SQLite")
    print("="*50)

    setup_gpio()
    lcd = LCD_I2C(LCD_I2C_ADDR, LCD_I2C_BUS)

    if lcd.lcd:
        lcd.write_line(0, "Iniciando...")

    beep(200)

    # Threads
    threading.Thread(target=thread_ciclo, daemon=True).start()
    threading.Thread(target=thread_lcd, args=(lcd,), daemon=True).start()

    print("[OK] Sistema pronto - Aguardando comandos do site")

    try:
        while True:
            teste_id, modelo, lote = verificar_comando()

            with lock:
                rodando_atual = estado['rodando']

            novo_rodando = teste_id is not None

            if novo_rodando != rodando_atual:
                with lock:
                    estado['rodando'] = novo_rodando

                    if novo_rodando:
                        estado['teste_id'] = teste_id
                        estado['modelo'] = modelo
                        estado['lote'] = lote
                        estado['ciclos'] = 0
                        print(f"[INICIO] {modelo} - {lote}")
                        beep(200)
                    else:
                        if estado['teste_id']:
                            tid = estado['teste_id']
                            ciclos_fim = estado['ciclos']
                            conn = get_db()
                            row = conn.execute(
                                "SELECT status FROM tests WHERE id=?", (tid,)
                            ).fetchone()
                            conn.close()
                            # Se o site já pôs stopped/completed/failed, não sobrescrever
                            if row is not None and row['status'] == 'running':
                                finalizar_teste(tid, ciclos_fim, 'completed')
                            print(f"[FIM] Ciclos: {ciclos_fim}")
                            beep(500)
                        estado['teste_id'] = None
                        estado['ciclos'] = 0

                controlar_leds(novo_rodando)

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n[ENCERRANDO]")
    finally:
        GPIO.output(RELE_PIN, GPIO.HIGH)
        GPIO.cleanup()
        print("[OK] Sistema desligado")

if __name__ == '__main__':
    main()
