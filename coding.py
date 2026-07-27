from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

client = Groq(api_key=os.getenv("OPENAI_API_KEY"))

def perguntar_ia(pergunta):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": (
                    "Você é um engenheiro de software sênior especialista em Python, "
                    "ESP32, sistemas embarcados e desenvolvimento web. "
                    "Sempre responda com código limpo, explicação clara e prática."
                )
            },
            {
                "role": "user",
                "content": pergunta
            }
        ]
    )

    return response.choices[0].message.content


# LOOP INTERATIVO
print("=== ASSISTENTE DE CODING (digite 'sair' para encerrar) ===")

while True:
    pergunta = input("\nO que você quer programar? -> ")

    if pergunta.lower() == "sair":
        break

    resposta = perguntar_ia(pergunta)

    print("\n--- RESPOSTA ---\n")
    print(resposta)