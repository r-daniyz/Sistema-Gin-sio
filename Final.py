import mysql.connector
from datetime import datetime

class Subscricao:
    def __init__(self, tipo, meses_fidelizacao=0):
        self.tipo = tipo.capitalize()
        self.meses_fidelizacao = meses_fidelizacao
        self.ativa = True

class Utilizador:
    def __init__(self, nome, email, senha):
        self.nome = nome
        self._email = None
        self.email = email
        self.senha = senha
        
    @property
    def email(self): return self._email
    
    @email.setter
    def email(self, valor):
        if "@" in valor and "." in valor: self._email = valor   
        else: raise ValueError("Email inválido!")

class Perfil(Utilizador):
    def __init__(self, nome, email, senha, subscricao_obj, peso, altura, cintura, idade, genero):
        super().__init__(nome, email, senha)
        self.subscricao_obj = subscricao_obj
        self.peso = peso
        self.altura = altura
        self.cintura = cintura
        self.idade = idade
        self.genero = genero.upper()
        self.tem_personal_trainer = True if subscricao_obj.tipo == "Prime" else False
        self.reservas = []
        self.id_conta = None

class Saude(Perfil):
    def calcular_IMC(self):
        return round(self.peso / (self.altura ** 2), 2)

    def calcular_MassaMagra(self):
        alt_cm = self.altura * 100
        if self.genero == "M":
            return round((1.10 * self.peso) - 128 * (self.peso / alt_cm)**2, 2)
        else:
            return round((1.07 * self.peso) - 148 * (self.peso / alt_cm)**2, 2)
        
    def relacao_cinturaAltura(self):
        return round(self.cintura / (self.altura * 100), 2)
    
    def calcular_TMB(self):
        alt_cm = self.altura * 100
        if self.genero == "M":
            return 10 * self.peso + 6.25 * alt_cm - 5 * self.idade + 5
        else:  
            return 10 * self.peso + 6.25 * alt_cm - 5 * self.idade - 161

class FitMyGoelaDB:
    def __init__(self):
        self.config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'FitMyGoela'
        }

    def conectar(self):
        try:
            return mysql.connector.connect(**self.config)
        except mysql.connector.Error as err:
            print(f"Erro de Conexão: {err}")
            return None

    def verificar_registo(self, email):
        conn = self.conectar()
        if not conn: return False
        cursor = conn.cursor()
        cursor.execute("SELECT idConta FROM CriarConta WHERE Email = %s", (email,))
        resultado = cursor.fetchone()
        conn.close()
        return resultado is not None

    def salvar_no_banco(self, obj_saude):
        conn = self.conectar()
        if not conn: 
            print("Não foi possível ligar à BD.")
            return
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO subscrição (TiposSubscrições, PersonalTrainer) VALUES (%s, %s)", 
                           (39.90, "Sim" if obj_saude.tem_personal_trainer else "Não"))
            id_sub = cursor.lastrowid

            info_string = f"{obj_saude.peso}|{obj_saude.altura}|{obj_saude.cintura}|{obj_saude.idade}|{obj_saude.genero}|{obj_saude.subscricao_obj.tipo}"
            sql_conta = """INSERT INTO CriarConta (Email, NomeUtilizador, Senha, Subscrição, InformaçõesPessoais, subscrição_idsubscrição) 
                           VALUES (%s, %s, %s, %s, %s, %s)"""
            cursor.execute(sql_conta, (obj_saude.email, obj_saude.nome, obj_saude.senha, 29.90, info_string, id_sub))
            id_conta_criada = cursor.lastrowid

            cursor.execute("INSERT INTO Login (NomeUtilizador, Senha) VALUES (%s, %s)", (obj_saude.nome, obj_saude.senha))
            id_login = cursor.lastrowid

            cursor.execute("INSERT INTO IniciarSessão (CriarConta_idConta, Login_idConta) VALUES (%s, %s)", (id_conta_criada, id_login))
            id_sessao = cursor.lastrowid

            cursor.execute("INSERT INTO Perfil (GestInfoPessoais, IniciarSessão_idConta) VALUES (%s, %s)", ("Ativo", id_sessao))
            id_perfil = cursor.lastrowid

            sql_saude = """INSERT INTO Saude (CalcIMC, `CalcRelCintura/altura`, CalcMassaMagra, CalcTMB, Perfil_idPerfil) 
                           VALUES (%s, %s, %s, %s, %s)"""
            cursor.execute(sql_saude, (obj_saude.calcular_IMC(), obj_saude.relacao_cinturaAltura(), 
                                      obj_saude.calcular_MassaMagra(), obj_saude.calcular_TMB(), id_perfil))

            conn.commit()
            print(f"\n CONTA CRIADA COM SUCESSO!")
        except mysql.connector.Error as err:
            conn.rollback()
            print(f" Erro de SQL: {err}")
        finally:
            conn.close()

    def fazer_login(self, email, senha):
        conn = self.conectar()
        if not conn: return None
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM CriarConta WHERE Email = %s AND Senha = %s", (email, senha))
        user = cursor.fetchone()
        conn.close()
        return user
    
    def guardar_reserva_aula(self, id_conta, aula):
        conn = self.conectar()
        if not conn:
            return False
        cursor = conn.cursor()
        try:
            sql = """
            INSERT INTO ReservaAula
            (idConta, nomeAula, sala, instrutor, dataAula)
            VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (
                id_conta,
                aula.nome,
                aula.sala,
                aula.instrutor,
                aula.data_hora
            ))
            conn.commit()
            return True
        except mysql.connector.Error as err:
            conn.rollback()
            print("Erro ao guardar reserva:", err)
            return False
        finally:
            conn.close()

    def apagar_reserva_aula(self, id_reserva):
        conn = self.conectar()
        if not conn:
            return False
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM ReservaAula WHERE idReserva = %s", (id_reserva,))
            conn.commit()
            return True
        except mysql.connector.Error as err:
            conn.rollback()
            print("Erro ao apagar reserva:", err)
            return False
        finally:
            conn.close()

    def carregar_reservas(self, id_conta):
        conn = self.conectar()
        if not conn: return []
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM ReservaAula WHERE idConta = %s ORDER BY dataAula",
            (id_conta,)
        )
        resultados = cursor.fetchall()
        conn.close()
        return resultados
    
    def reserva_existe(self, id_conta, data_aula):
        conn = self.conectar()
        if not conn: return False
        cursor = conn.cursor()
        cursor.execute(
            "SELECT idReserva FROM ReservaAula WHERE idConta=%s AND dataAula=%s",
            (id_conta, data_aula)
        )
        resultado = cursor.fetchone()
        conn.close()
        return resultado is not None

class Aula:
    def __init__(self, nome, sala, instrutor, vagas, data_hora):
        self.nome = nome
        self.sala = sala
        self.instrutor = instrutor
        self.vagas = vagas
        self.data_hora = data_hora

aulas_disponiveis = [
    Aula("Spinning", "Sala 1", "Carlos", 10, datetime(2026, 2, 25, 19, 0)),
    Aula("Yoga", "Sala 2", "Ana", 8, datetime(2026, 2, 25, 19, 0)),
    Aula("CrossFit", "Sala 3", "Rui", 12, datetime(2026, 2, 25, 19, 0))
]

def menu_principal(user_obj):
    db = FitMyGoelaDB()

    while True:
        print("\n" + "="*40)
        print("           🤰 Fit My Goela 💪")
        print("="*40)
        print("1. Reservar uma aula ")
        print("2. Treinos pré definidos ")
        print("3. Personal trainers")
        print("4. Saúde")
        print("5. Perfil")
        print("6. Reservas feitas ")
        print("0. Sair")
        print("="*40)

        op = input("\nEscolha uma opção: ")

        if op == "1":
            print("\n--- Reservar Aula ---")

            for i, aula in enumerate(aulas_disponiveis, start=1):
                data = aula.data_hora.strftime("%d/%m/%Y")
                hora = aula.data_hora.strftime("%H:%M")
                print(f"{i}. {aula.nome} | {aula.sala} | {aula.instrutor} | {data} às {hora} | Vagas: {aula.vagas}")

            try:
                escolha = int(input("Escolhe a aula (nº): "))
                if escolha < 1 or escolha > len(aulas_disponiveis):
                    print("Escolha inválida.")
                    continue
            except ValueError:
                print("Escolha inválida.")
                continue

            aula_escolhida = aulas_disponiveis[escolha - 1]

            if db.reserva_existe(user_obj.id_conta, aula_escolhida.data_hora):
                print("Erro: Já tens uma reserva para essa data e hora!")
                continue

            if aula_escolhida.vagas > 0:
                sucesso = db.guardar_reserva_aula(user_obj.id_conta, aula_escolhida)
                if sucesso:
                    aula_escolhida.vagas -= 1
                    print(f"Reserva efetuada para {aula_escolhida.nome}!")
                else:
                    print("Erro ao guardar reserva na base de dados.")
            else:
                print("Não há vagas.")

        elif op == "2":

            while True:
                print(f"\n" + "="*40)
                print("EXERCÍCIOS")
                print("="*40)
                print("1. Peito (Pectoralis)")
                print("2. Costas (Dorsais/Lombar)")
                print("3. Pernas (Quadríceps/Isquios)")
                print("4. Braços (Bíceps/Tríceps)")
                print("5. Ombros (Deltoides)")
                print("0. Voltar")
                
                escolha = input("\nSelecione o grupo muscular para ver as opções: ")

                if escolha == "1":
                    print("\n--- EXERCÍCIOS DE PEITO ---")
                    print("* Supino Plano (Barra ou Halteres)")
                    print("* Supino Inclinado (Foco na parte superior)")
                    print("* Peck Deck / Voador (Máquina)")
                    print("* Crossover (Polia Alta ou Baixa)")
                    print("* Flexões de Braços (Peso do corpo)")
                    print("* Fly com Halteres")
                    input("\nPressione Enter para continuar...")

                elif escolha == "2":
                    print("\n--- EXERCÍCIOS DE COSTAS ---")
                    print("* Puxada à Frente (Pulley)")
                    print("* Remada Baixa com Triângulo")
                    print("* Remada Unilateral com Halter (Serrote)")
                    print("* Pull-over com Corda")
                    print("* Elevações (Barra Fixa)")
                    print("* Hiperextensões (Lombar)")
                    input("\nPressione Enter para continuar...")

                elif escolha == "3":
                    print("\n--- EXERCÍCIOS DE PERNAS ---")
                    print("* Agachamento (Livre ou na Smith)")
                    print("* Leg Press 45º")
                    print("* Cadeira Extensora (Quadríceps)")
                    print("* Mesa Flexora (Isquiotibiais)")
                    print("* Afundo / Lunge com Halteres")
                    print("* Prensa de Gémeos (Panturrilha)")
                    input("\nPressione Enter para continuar...")

                elif escolha == "4":
                    print("\n--- EXERCÍCIOS DE BRAÇOS ---")
                    print("[Bíceps]: Rosca Direta, Rosca Martelo, Rosca Concentrada")
                    print("[Tríceps]: Corda na Polia, Testa com Barra, Dip (Mergulho)")
                    print("[Antebraço]: Rosca Inversa, Flexão de Punho")
                    input("\nPressione Enter para continuar...")

                elif escolha == "5":
                    print("\n--- EXERCÍCIOS DE OMBROS ---")
                    print("* Desenvolvimento Arnold")
                    print("* Elevação Lateral com Halteres")
                    print("* Elevação Frontal (Anilha ou Barra)")
                    print("* Face Pull (Corda na Polia)")
                    print("* Remada Alta (Trapézio)")
                    input("\nPressione Enter para continuar...")

                elif escolha == "0":
                    break
                else:
                    print("Opção inválida!")

        elif op == "3":
            print("\n" + "="*40)
            print("SESSÃO COM PT MARCO")
            print("="*40)
            
            if not user_obj.tem_personal_trainer:
                print(" Acesso Negado: Esta opção só está disponível para planos PRIME.")
                print("Faz o upgrade do teu plano para falares com o PT.")
            else:
                while True:
                    print(f"\nOlá {user_obj.nome.upper()}! Sou o teu PT Marco.")
                    print("Qual o plano de treino que queres realizar hoje?")
                    print("1. Plano de Peito e Tríceps")
                    print("2. Plano de Costas e Bíceps")
                    print("3. Plano de Pernas Completo")
                    print("4. Plano de Ombros e Abdominais")
                    print("0. Voltar ao Menu Principal")
                    
                    escolha_pt = input("\nEscolha o plano: ")

                    if escolha_pt == "1":
                        print("\n" + "-"*35)
                        print(" PLANO: PEITO E TRÍCEPS")
                        print("-" * 35)
                        print("1. Supino Plano: 4 séries x 10 repetições")
                        print("2. Supino Inclinado Halteres: 3 séries x 12 repetições")
                        print("3. Peck Deck (Voador): 3 séries x 15 repetições")
                        print("4. Tríceps Corda: 4 séries x 12 repetições")
                        print("5. Tríceps Testa: 3 séries x 10 repetições")
                        print("6. Flexões: 3 séries até à falha")
                        input("\nPressione Enter para continuar...")

                    elif escolha_pt == "2":
                        print("\n" + "-"*35)
                        print(" PLANO: COSTAS E BÍCEPS")
                        print("-" * 35)
                        print("1. Puxada à Frente (Pulley): 4 séries x 12 repetições")
                        print("2. Remada Baixa: 4 séries x 10 repetições")
                        print("3. Puxada Unilateral (Serrote): 3 séries x 12 repetições")
                        print("4. Rosca Direta (Barra): 4 séries x 10 repetições")
                        print("5. Rosca Martelo (Halteres): 3 séries x 12 repetições")
                        print("6. Rosca Concentrada: 3 séries x 12 repetições")
                        input("\nPressione Enter para continuar...")

                    elif escolha_pt == "3":
                        print("\n" + "-"*35)
                        print(" PLANO: PERNAS COMPLETO")
                        print("-" * 35)
                        print("1. Agachamento Livre: 4 séries x 10 repetições")
                        print("2. Leg Press 45º: 3 séries x 12 repetições")
                        print("3. Extensora: 4 séries x 15 repetições")
                        print("4. Mesa Flexora: 4 séries x 12 repetições")
                        print("5. Peso Morto Rumeno: 3 séries x 10 repetições")
                        print("6. Gémeos em pé: 4 séries x 20 repetições")
                        input("\nPressione Enter para continuar...")

                    elif escolha_pt == "4":
                        print("\n" + "-"*35)
                        print(" PLANO: OMBROS E ABDOMINAIS")
                        print("-" * 35)
                        print("1. Desenvolvimento Militar: 4 séries x 10 repetições")
                        print("2. Elevação Lateral: 4 séries x 12 repetições")
                        print("3. Face Pull: 3 séries x 15 repetições")
                        print("4. Crunch Abdominal: 4 séries x 25 repetições")
                        print("5. Prancha: 3 séries x 1 minuto")
                        print("6. Elevação de Pernas: 3 séries x 15 repetições")
                        input("\nPressione Enter para continuar...")

                    elif escolha_pt == "0":
                        print("Bom treino!")
                        break
                    else:
                        print("Opção inválida!")

        elif op == "4":
            print(f"\n--- Relatório de Saúde ---")
            print(f"Índice de Massa Corporal: {user_obj.calcular_IMC()}")
            print(f"Taxa Metabólica Basal: {user_obj.calcular_TMB()} kcal")
            print(f"Massa Magra: {user_obj.calcular_MassaMagra()} kg")
            print(f"Rel. Cintura/Altura: {user_obj.relacao_cinturaAltura()}")

        elif op == "5":
            while True:
                print(f"\n" + "="*40)
                print(f"       PERFIL DE {user_obj.nome.upper()}")
                print("="*40)
                print(f"1. Nome: {user_obj.nome}")
                print(f"2. Email: {user_obj.email}")
                print(f"3. Senha: {'*' * len(user_obj.senha)}")
                print(f"4. Peso: {user_obj.peso} kg")
                print(f"5. Altura: {user_obj.altura} m")
                print(f"6. Cintura: {user_obj.cintura} cm")
                print(f"7. Idade: {user_obj.idade}")
                print(f"8. Género: {user_obj.genero}")
                print(f"9. Plano: {user_obj.subscricao_obj.tipo}")
                print("0. Voltar")
                print("-" * 40)
                
                escolha_edit = input("Escolha o número (1-9) para alterar ou 0 para sair: ")
                
                if escolha_edit == "0":
                    break

                try:
                    sucesso_validacao = True
                    
                    if escolha_edit == "1":
                        novo = input("Novo Nome: ").strip()
                        if len(novo) > 1: user_obj.nome = novo
                        else: 
                            print(" Erro: Nome demasiado curto."); sucesso_validacao = False

                    elif escolha_edit == "2":
                        novo = input("Novo Email: ").strip()
                        if "@" in novo and "." in novo: user_obj.email = novo 
                        else: 
                            print(" Erro: Email inválido."); sucesso_validacao = False

                    elif escolha_edit == "3":
                        novo = input("Nova Senha (min 6): ")
                        if len(novo) >= 6: user_obj.senha = novo
                        else: 
                            print(" Erro: Senha muito curta!"); sucesso_validacao = False

                    elif escolha_edit == "4":
                        valor = float(input("Novo Peso (kg): "))
                        if 30 < valor < 300: user_obj.peso = valor
                        else: 
                            print(" Erro: Peso fora dos limites."); sucesso_validacao = False

                    elif escolha_edit == "5":
                        valor = float(input("Nova Altura (m): "))
                        if 1.0 < valor < 2.5: user_obj.altura = valor
                        else: 
                            print(" Erro: Altura inválida (ex: 1.75)."); sucesso_validacao = False

                    elif escolha_edit == "6":
                        valor = float(input("Nova Cintura (cm): "))
                        if 40 < valor < 200: user_obj.cintura = valor
                        else: 
                            print(" Erro: Valor de cintura irrealista."); sucesso_validacao = False

                    elif escolha_edit == "7":
                        valor = int(input("Nova Idade: "))
                        if 14 < valor < 110: user_obj.idade = valor
                        else: 
                            print(" Erro: Idade não permitida."); sucesso_validacao = False

                    elif escolha_edit == "8":
                        novo = input("Género (M/F): ").strip().upper()
                        if novo in ["M", "F"]: 
                            user_obj.genero = novo
                        else: 
                            print(" Erro: Género inválido! Escreve apenas M ou F."); sucesso_validacao = False

                    elif escolha_edit == "9":
                        LARGURA = 51
                        ESPACO = "       "

                        plano_flex = [
                            "=" * LARGURA,
                            "Planos".center(LARGURA),
                            "=" * LARGURA,
                            "Flex".center(LARGURA),
                            "- Treina nos clubes da tua zona",
                            "- Reserva 1 aula por dia com 36h de antecedência",
                            "- Acede quando quiseres",
                            "- Planos de treino na tua app",
                            "- Planos de nutrição e receitas à tua medida",
                            "- FitDrink Bebidas vitaminadas por apenas 4,90€/mês",
                            "- 32,90€/mês",
                            "=" * LARGURA
                        ]

                        plano_prime = [
                            "=" * LARGURA,
                            "Planos".center(LARGURA),
                            "=" * LARGURA,
                            "Prime".center(LARGURA),
                            "- Acesso ilimitado a aulas",
                            "- Reserva sem limite de antecedência",
                            "- Personal Trainer incluído",
                            "- Avaliações físicas mensais",
                            "- Planos premium exclusivos",
                            "- FitDrink incluído no plano",
                            ""
                            "- 39,90€/mês",
                            "=" * LARGURA
                        ]

                        max_linhas = max(len(plano_flex), len(plano_prime))

                        while len(plano_flex) < max_linhas:
                            plano_flex.insert(-1, "")

                        while len(plano_prime) < max_linhas:
                            plano_prime.insert(-1, "")

                        for flex, prime in zip(plano_flex, plano_prime):
                            print(flex.ljust(LARGURA) + ESPACO + prime.ljust(LARGURA))
                            
                        novo = input("Plano (Flex/Prime): ").strip().capitalize()
                        if novo in ["Flex", "Prime"]:
                            user_obj.subscricao_obj.tipo = novo
                            user_obj.tem_personal_trainer = (novo == "Prime")
                        else: 
                            print(" Erro: Plano inexistente."); sucesso_validacao = False
                    
                    else:
                        print("Opção inválida.")
                        continue

                    if sucesso_validacao:
                        conn = db.conectar()
                        if conn:
                            cursor = conn.cursor()
                            info_str = f"{user_obj.peso}|{user_obj.altura}|{user_obj.cintura}|{user_obj.idade}|{user_obj.genero}|{user_obj.subscricao_obj.tipo}"
                            sql_cc = "UPDATE CriarConta SET NomeUtilizador=%s, Email=%s, Senha=%s, InformaçõesPessoais=%s WHERE idConta=%s"
                            cursor.execute(sql_cc, (user_obj.nome, user_obj.email, user_obj.senha, info_str, user_obj.id_conta))
                            
                            sql_s = """UPDATE Saude s 
                                       JOIN Perfil p ON s.Perfil_idPerfil = p.idPerfil
                                       JOIN IniciarSessão i ON p.IniciarSessão_idConta = i.idConta
                                       SET s.CalcIMC=%s, s.`CalcRelCintura/altura`=%s, s.CalcMassaMagra=%s, s.CalcTMB=%s
                                       WHERE i.CriarConta_idConta=%s"""
                            cursor.execute(sql_s, (user_obj.calcular_IMC(), user_obj.relacao_cinturaAltura(), 
                                                   user_obj.calcular_MassaMagra(), user_obj.calcular_TMB(), user_obj.id_conta))
                            
                            conn.commit()
                            conn.close()
                            print("\n Dados validados e guardados")

                except ValueError:
                    print(" Erro: Por favor, insere um valor numérico válido.")
        elif op == "6":
            reservas_bd = db.carregar_reservas(user_obj.id_conta)

            print("\n" + "="*40)
            print("      MINHAS RESERVAS ATIVAS")
            print("="*40)

            if not reservas_bd:
                print("Não tens nenhuma aula reservada.")
            else:
                for i, r in enumerate(reservas_bd, start=1):
                    data = r["dataAula"].strftime("%d/%m/%Y")
                    hora = r["dataAula"].strftime("%H:%M")
                    print(f"{i}. {r['nomeAula']} | {r['sala']} | {r['instrutor']} | {data} às {hora}")

                print("-" * 40)
                print("0. Voltar")

                try:
                    canc_op = int(input("\nEscolha o nº para CANCELAR ou 0 para sair: "))
                except ValueError:
                    print("Entrada inválida.")
                    continue

                if canc_op > 0 and canc_op <= len(reservas_bd):
                    reserva = reservas_bd[canc_op - 1]
                    sucesso = db.apagar_reserva_aula(reserva["idReserva"])
                    if sucesso:
                        for aula in aulas_disponiveis:
                            if aula.nome == reserva["nomeAula"] and aula.data_hora == reserva["dataAula"]:
                                aula.vagas += 1
                                break
                        print(f"Sucesso: Reserva de '{reserva['nomeAula']}' cancelada.")
                    else:
                        print("Erro ao cancelar reserva na BD.")
                elif canc_op == 0:
                    continue
                else:
                    print("Escolha inválida.")

        elif op == "0":
            print("A encerrar sessão...")
            break

def mostrar_menu_inicial():
    db = FitMyGoelaDB()
    while True:
        print("\n" + "="*40)
        print("       SISTEMA FITMYGOELA V1.0")
        print("="*40)
        print("1. Criar Conta")
        print("2. Iniciar Sessão")
        print("3. Eliminar Conta")
        print("0. Sair")
        print("="*40)
        
        op = input("\nEscolha uma opção: ")

        if op == "1":
            print("\n--- NOVO REGISTO ---")
            email = input("Email: ").strip()
            if db.verificar_registo(email):
                print("  Erro: Email já existe!")
                continue
            
            if "@" not in email or "." not in email:
                print("  Erro: Formato de email inválido!")
                continue

            nome = input("Nome: ").strip()
            if len(nome) < 2:
                print("  Erro: Nome muito curto!")
                continue

            senha = input("Senha (min 6): ")
            if len(senha) < 6:
                print("  Erro: Senha muito curta!")
                continue

            try:
                p = float(input("Peso (kg): "))
                if p < 30 or p > 300: raise ValueError("Peso fora dos limites.")

                a = float(input("Altura (m): "))
                if a < 1.0 or a > 2.5: raise ValueError("Altura inválida.")

                c = float(input("Cintura (cm): "))
                if c < 40 or c > 200: raise ValueError("Cintura inválida.")

                i = int(input("Idade: "))
                if i < 14 or i > 110: raise ValueError("Idade não permitida.")

                g = input("Género (M/F): ").strip().upper()
                if g not in ["M", "F"]:
                    print("  Erro: Género inválido! Escolhe M ou F.")
                    continue


                LARGURA = 51
                ESPACO = "       "

                plano_flex = [
                    "=" * LARGURA,
                    "Planos".center(LARGURA),
                    "=" * LARGURA,
                    "Flex".center(LARGURA),
                    "- Treina nos clubes da tua zona",
                    "- Reserva 1 aula por dia com 36h de antecedência",
                    "- Acede quando quiseres",
                    "- Planos de treino na tua app",
                    "- Planos de nutrição e receitas à tua medida",
                    "- FitDrink Bebidas vitaminadas por apenas 4,90€/mês",
                    "- 32,90€/mês",
                    "=" * LARGURA
                ]

                plano_prime = [
                    "=" * LARGURA,
                    "Planos".center(LARGURA),
                    "=" * LARGURA,
                    "Prime".center(LARGURA),
                    "- Acesso ilimitado a aulas",
                    "- Reserva sem limite de antecedência",
                    "- Personal Trainer incluído",
                    "- Avaliações físicas mensais",
                    "- Planos premium exclusivos",
                    "- FitDrink incluído no plano",
                    ""
                    "- 39,90€/mês",
                    "=" * LARGURA
                ]

                max_linhas = max(len(plano_flex), len(plano_prime))

                while len(plano_flex) < max_linhas:
                    plano_flex.insert(-1, "")

                while len(plano_prime) < max_linhas:
                    plano_prime.insert(-1, "")

                for flex, prime in zip(plano_flex, plano_prime):
                    print(flex.ljust(LARGURA) + ESPACO + prime.ljust(LARGURA))

                
                while True:
                    plano = input("Plano (Flex/Prime): ").strip().capitalize()
                    if plano not in ["Flex", "Prime"]:
                        print("  Erro: Plano inválido!")
                        continue

                    confirm = input(f"Confirmas o plano {plano}? (S/N): ").strip().upper()
                    if confirm == "S":
                        break
                    elif confirm == "N":
                        print("Ok! Escolhe outro plano.")
                        continue
                    else:
                        print("Resposta inválida! Responde S ou N.")

                
                sub_obj = Subscricao(plano)
                novo_user = Saude(nome, email, senha, sub_obj, p, a, c, i, g)
                db.salvar_no_banco(novo_user)
                
            except ValueError as e:
                print(f"  Erro nos dados: {e}. Certifica-te que usas números onde pedido.")

        elif op == "2":
            email = input("Email: ")
            senha = input("Senha: ")
            dados = db.fazer_login(email, senha)
            
            if dados:
                print(f"\n BEM-VINDO, {dados['NomeUtilizador']}!")

                info = dados['InformaçõesPessoais'].split('|')
                sub = Subscricao(info[5])
                user_logado = Saude(dados['NomeUtilizador'], dados['Email'], dados['Senha'], 
                                   sub, float(info[0]), float(info[1]), 
                                   float(info[2]), int(info[3]), info[4])
                
                user_logado.id_conta = dados['idConta']

                menu_principal(user_logado)
            else:
                print("\n Login falhou. Verifica os dados.")

        elif op == "3":
            email = input("Email da conta a eliminar: ")
            conn = db.conectar()
            if conn:
                cursor = conn.cursor()
                try:
                    cursor.execute("SELECT idConta FROM CriarConta WHERE Email = %s", (email,))
                    resultado = cursor.fetchone()
                    
                    if resultado:
                        id_conta = resultado[0]
                        
                        cursor.execute("SELECT idConta FROM IniciarSessão WHERE CriarConta_idConta = %s", (id_conta,))
                        sessao = cursor.fetchone()
                        
                        if sessao:
                            id_sessao = sessao[0]
                            cursor.execute("SELECT idPerfil FROM Perfil WHERE IniciarSessão_idConta = %s", (id_sessao,))
                            perfil = cursor.fetchone()
                            
                            if perfil:
                                id_perfil = perfil[0]
                                cursor.execute("DELETE FROM Saude WHERE Perfil_idPerfil = %s", (id_perfil,))
                                cursor.execute("DELETE FROM Perfil WHERE idPerfil = %s", (id_perfil,))
                            
                            cursor.execute("DELETE FROM IniciarSessão WHERE idConta = %s", (id_sessao,))
                        
                        cursor.execute("DELETE FROM CriarConta WHERE idConta = %s", (id_conta,))
                        
                        conn.commit()
                        print(f" Conta {email} e todos os dados associados foram eliminados.")
                    else:
                        print(" Email não encontrado.")
                        
                except mysql.connector.Error as err:
                    conn.rollback()
                    print(f" Erro ao eliminar: {err}")
                finally:
                    conn.close()

        elif op == "0":
            break

if __name__ == "__main__":
    mostrar_menu_inicial()
  