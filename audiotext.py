import cv2
import mediapipe as mp
import time
import sys
import pyttsx3  # pip install pyttsx3

# Inicializa o engine de TTS
engine = pyttsx3.init()
engine.setProperty('rate', 150)  # velocidade da fala


# Função auxiliar para falar e esperar
def speak(texto):
    engine.say(texto)
    engine.runAndWait()


# Inicializar MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# URL da câmera ESP32
URL = "http://192.168.68.202"


def contar_dedos(hand_landmarks):
    dedos = 0
    tips = [4, 8, 12, 16, 20]
    # Polegar
    if hand_landmarks.landmark[tips[0]].x < hand_landmarks.landmark[tips[0]-1].x:
        dedos += 1
    # Demais dedos
    for tip in tips[1:]:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip-2].y:
            dedos += 1
    return dedos


def ajustar_camera():
    """Preview sem texto, só vídeo. Fala instruções por áudio."""
    cap = cv2.VideoCapture(URL + ":81/stream")
    if not cap.isOpened():
        print("Nao foi possivel abrir a camera")
        sys.exit(1)

    cv2.namedWindow("Ajuste de Camera", cv2.WINDOW_NORMAL)
    # cv2.resizeWindow("Ajuste de Camera", 240, 240)

    speak("Ajuste a posição da câmera. Pressione S para iniciar ou Q para sair.")
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        frame = cv2.flip(frame, 1)
        cv2.imshow("Ajuste de Camera", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('s'):
            break
        elif key == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            sys.exit(1)

    cap.release()
    cv2.destroyWindow("Ajuste de Camera")

def capturar_dedos(nome_selecao, opcoes, tempo_selecao=4.0):
    """Fala instrucoes e opções, captura dedos e retorna o valor."""
    # Fala instrução e cada opção
    speak(f"Selecao: {nome_selecao}.")
    for opc in opcoes:
        speak(opc)

    cap = cv2.VideoCapture(URL + ":81/stream")
    if not cap.isOpened():
        print("Nao foi possivel abrir a camera")
        return -1

    cv2.namedWindow("Totem de Atendimento", cv2.WINDOW_NORMAL)
    # cv2.resizeWindow("Totem de Atendimento", 640, 640)

    dedos_anteriores = -1
    tempo_inicio = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resultados = hands.process(frame_rgb)

        dedos = 0
        if resultados.multi_hand_landmarks:
            for hand_landmarks in resultados.multi_hand_landmarks:
                dedos = contar_dedos(hand_landmarks)
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        # Só mostramos o vídeo cru
        cv2.imshow("Totem de Atendimento", frame)

        # Verifica estabilidade
        if dedos == dedos_anteriores:
            if time.time() - tempo_inicio >= tempo_selecao:
                cap.release()
                cv2.destroyAllWindows()
                speak(f"{dedos} dedos detectados.")
                return dedos
        else:
            dedos_anteriores = dedos
            tempo_inicio = time.time()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            return -1

    cap.release()
    cv2.destroyAllWindows()
    return -1

def main():
    ajustar_camera()

    pedido = {}

    # Hamburguer
    while True:
        escolha = capturar_dedos(
            "Hamburguer (1 a 3 dedos)",
            ["Um: Hamburguer Classico", "Dois: Hamburguer Bacon", "Tres: Hamburguer Vegano"],
            tempo_selecao=4.0
        )
        if escolha in [1,2,3]:
            pedido['hamburguer'] = escolha
            break
        else:
            speak("Escolha invalida para hamburguer. Tente novamente.")

    # Refrigerante
    while True:
        escolha = capturar_dedos(
            "Refrigerante (1 ou 2 dedos)",
            ["Um: Coca Cola", "Dois: Guarana"],
            tempo_selecao=4.0
        )
        if escolha in [1,2]:
            pedido['refrigerante'] = escolha
            break
        else:
            speak("Escolha invalida para refrigerante. Tente novamente.")

    # Batata
    while True:
        escolha = capturar_dedos(
            "Batata frita? (Zero ou Um dedo)",
            ["Zero: Sem Batata", "Um: Com Batata"],
            tempo_selecao=4.0
        )
        if escolha in [0,1]:
            pedido['batata'] = escolha
            break
        else:
            speak("Escolha invalida para batata. Tente novamente.")

    # Fala o resumo do pedido
    summary = (
        f"Pedido finalizado. "
        f"Hamburguer: {pedido['hamburguer']}. "
        f"Refrigerante: {pedido['refrigerante']}. "
        f"Batata frita: {'Sim' if pedido['batata']==1 else 'Nao'}."
    )
    speak(summary)
    print("\n===== Pedido Final =====")
    print(f"Hamburguer: {pedido['hamburguer']}")
    print(f"Refrigerante: {pedido['refrigerante']}")
    print(f"Batata Frita: {'SIM' if pedido['batata']==1 else 'NAO'}")
    print("========================")

if __name__ == "__main__":
    main()
