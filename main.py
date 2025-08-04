import cv2
import mediapipe as mp
import time
import sys

# Inicializar MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# ESP32 URL
URL = "http://10.24.171.202"


def contar_dedos(hand_landmarks):
    dedos = 0
    tips = [4, 8, 12, 16, 20]
    # Polegar (comparando eixo x)
    if hand_landmarks.landmark[tips[0]].x < hand_landmarks.landmark[tips[0] - 1].x:
        dedos += 1
    # Outros dedos (comparando eixo y)
    for tip in tips[1:]:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y:
            dedos += 1
    return dedos


def ajustar_camera():
    """
    Preview para o usuario ajustar a posicao da camera.
    Pressione 's' para iniciar a selecao ou 'q' para sair.
    """
    cap = cv2.VideoCapture(URL + ":81/stream")
    if not cap.isOpened():
        print("Nao foi possivel abrir a camera")
        sys.exit(1)

    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        frame = cv2.flip(frame, 1)
        cv2.putText(frame,
                    "Ajuste posicao da camera e pressione 's' para iniciar (q para sair)",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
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


def capturar_dedos(instrucao, opcoes, tempo_selecao=4.0):
    """
    Conta dedos estaveis por 'tempo_selecao' segundos e retorna o numero detectado.
    Pressione 'q' para cancelar e repetir.
    """
    cap = cv2.VideoCapture(URL + ":81/stream")
    if not cap.isOpened():
        print("Nao foi possivel abrir a camera")
        return -1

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

        # Desenhar instrucao e opcoes
        cv2.rectangle(frame, (0, 0), (640, 60), (50, 50, 50), -1)
        cv2.putText(frame, instrucao, (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        y = 80
        for opc in opcoes:
            cv2.putText(frame, opc, (10, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            y += 40

        # Mostrar contagem atual de dedos
        cv2.putText(frame, f"Dedos detectados: {dedos}", (400, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

        # Verifica estabilidade
        if dedos == dedos_anteriores:
            if time.time() - tempo_inicio >= tempo_selecao:
                cap.release()
                cv2.destroyAllWindows()
                return dedos
        else:
            dedos_anteriores = dedos
            tempo_inicio = time.time()

        cv2.imshow("Totem de Atendimento", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            return -1

    # nunca chega aqui
    cap.release()
    cv2.destroyAllWindows()
    return -1

def main():
    # Ajuste de camera apenas uma vez
    ajustar_camera()

    pedido = {}

    # Seleção hamburguer (1-3)
    while True:
        escolha = capturar_dedos(
            "Escolha o Hamburguer (1-3 dedos)",
            ["1 - Hamburguer Classico", "2 - Hamburguer Bacon", "3 - Hamburguer Vegano"],
            tempo_selecao=4.0
        )
        if escolha in [1, 2, 3]:
            pedido['hamburguer'] = escolha
            break
        else:
            print("Escolha invalida para hamburguer! Tente novamente.")

    # Seleção refrigerante (1-2)
    while True:
        escolha = capturar_dedos(
            "Escolha o Refrigerante (1-2 dedos)",
            ["1 - Coca-Cola", "2 - Guarana"],
            tempo_selecao=4.0
        )
        if escolha in [1, 2]:
            pedido['refrigerante'] = escolha
            break
        else:
            print("Escolha invalida para refrigerante! Tente novamente.")

    # Seleção batata (0-1)
    while True:
        escolha = capturar_dedos(
            "Quer Batata Frita? (0 ou 1 dedo)",
            ["0 - Sem Batata", "1 - Com Batata"],
            tempo_selecao=4.0
        )
        if escolha in [0, 1]:
            pedido['batata'] = escolha
            break
        else:
            print("Escolha invalida para batata! Tente novamente.")

    # Mostrar pedido final
    print("\n===== Pedido Final =====")
    print(f"Hamburguer: {pedido['hamburguer']}")
    print(f"Refrigerante: {pedido['refrigerante']}")
    print(f"Batata Frita: {'SIM' if pedido['batata'] == 1 else 'NAO'}")
    print("========================")

if __name__ == "__main__":
    main()
