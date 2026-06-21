class Parser:
    def __init__(self, tokens):

        self.tokens = tokens
        self.atual = 0
        self.erros = []
        self.tabela_simbolos=[]
        self.erros_semanticos =[]
        self.escopo=["global"]
        self.contador_escopo=0
    
    # =====================================================
    # GERENCIAMENTO DE ESCOPO E SÍMBOLOS
    # =====================================================

    def escopo_atual(self):
        return self.escopo[-1]

    def novo_escopo(self, nome="bloco"):
        self.contador_escopo += 1
        self.escopo.append(f"{nome}_{self.contador_escopo}")

    def sair_escopo(self):
        if len(self.escopo) > 1:
            self.escopo.pop()

    def buscar_simbolo(self, nome):
        # Procura do escopo mais interno para o mais externo
        for escopo in reversed(self.escopo):
            for s in self.tabela_simbolos:
                if s["nome"] == nome and s["escopo"] == escopo:
                    return s
        return None

    # =====================================================
    # Funcionalidades
    # =====================================================

    def analisaToken(self):

        if self.atual >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[self.atual]

    def acabou(self):
        return self.analisaToken().tipo == "EOF"

    def avancar(self):
        if not self.acabou():
            self.atual += 1

        return self.tokens[max(0, self.atual - 1)]

    def verificar(self, tipo):
        return self.analisaToken().tipo == tipo

    def match(self, *tipos):
        for tipo in tipos:
            if self.verificar(tipo):
                self.avancar()
                return True
        return False

    def consumir(self, tipo, mensagem):
        if self.verificar(tipo):
            return self.avancar()

        token = self.analisaToken()

        if token.tipo == "EOF":
            erro = (
                f"[ERRO SINTÁTICO] "
                f"Fim inesperado do arquivo. "
                f"{mensagem}"
            )
        else:
            erro = (
                f"[ERRO SINTÁTICO] "
                f"Linha {token.linha}, coluna {token.coluna}: "
                f"{mensagem}. "
                f"Encontrado '{token.lexema}'"
            )

        self.erros.append(erro)

        self.sincronizar()

        return None

    # =====================================================
    # RECUPERAÇÃO DE ERRO
    # =====================================================

    def sincronizar(self):
        self.avancar()
        while not self.acabou():
            if self.analisaToken().tipo == "SEMICOLON":
                self.avancar()
                return

            if self.analisaToken().tipo in (
                "IF",
                "ELSE",
                "WHILE",
                "FOR",
                "RETURN",
                "INT_TYPE",
                "FLOAT_TYPE",
                "CHAR_TYPE",
                "BOOL_TYPE",
                "STRING_TYPE",
                "RBRACE"
            ):
                return

            self.avancar()

    # =====================================================
    # PARSE PRINCIPAL
    # =====================================================

    def parse(self):
        while not self.acabou():
            self.declaracao_ou_comando()

    # =====================================================
    # DECLARAÇÕES E COMANDOS
    # =====================================================

    def declaracao_ou_comando(self):
        if self.match(
            "INT_TYPE",
            "FLOAT_TYPE",
            "CHAR_TYPE",
            "BOOL_TYPE",
            "STRING_TYPE"
        ):
            self.declaracao()
            return

        # ---------------------------------------------
        # IF
        # ---------------------------------------------

        if self.match("IF"):
            self.if_statement()
            return

        # ---------------------------------------------
        # ELSE órfão
        # ---------------------------------------------

        if self.match("ELSE"):
            token = self.analisaToken()
            self.erros.append(
                f"[ERRO SINTÁTICO] "
                f"Linha {token.linha}: "
                f"'else' sem 'if'"
            )

            self.sincronizar()
            return

        # ---------------------------------------------
        # WHILE
        # ---------------------------------------------

        if self.match("WHILE"):
            self.while_statement()
            return

        # ---------------------------------------------
        # FOR
        # ---------------------------------------------

        if self.match("FOR"):
            self.for_statement()
            return

        # ---------------------------------------------
        # RETURN
        # ---------------------------------------------

        if self.match("RETURN"):
            self.return_statement()
            return

        # ---------------------------------------------
        # BLOCO
        # ---------------------------------------------

        if self.match("LBRACE"):
            self.bloco()
            return

        # ---------------------------------------------
        # ATRIBUIÇÃO
        # ---------------------------------------------

        if self.verificar("IDENTIFIER"):
            self.atribuicao()
            return

        # ---------------------------------------------
        # ERRO
        # ---------------------------------------------

        token = self.analisaToken()

        self.erros.append(
            f"[ERRO SINTÁTICO] "
            f"Linha {token.linha}, coluna {token.coluna}: "
            f"comando ou declaração inválida perto de '{token.lexema}'"
        )

        self.sincronizar()

    # =====================================================
    # BLOCO
    # =====================================================

    def bloco(self):
        self.novo_escopo()
        
        while (not self.verificar("RBRACE") and not self.acabou()):
            self.declaracao_ou_comando()

        if self.acabou():
            self.erros.append("[ERRO SINTÁTICO] ""Fim inesperado do arquivo. ""Bloco '{' não fechado")
            return

        self.consumir("RBRACE", "Esperado '}'")
        self.sair_escopo()

    # =====================================================
    # DECLARAÇÃO
    # =====================================================

    def declaracao(self):
        tipo = self.tokens[self.atual - 1].tipo       
        identificador = self.consumir("IDENTIFIER","Esperado identificador")
        
        if identificador is None:
            return

        # --- CHECAGEM SEMÂNTICA 1: REDECLARAÇÃO NO MESMO ESCOPO ---
        escopo_atual = self.escopo_atual()
        ja_declarada = False
        
        for s in self.tabela_simbolos:
            if s["nome"] == identificador.lexema and s["escopo"] == escopo_atual:
                ja_declarada = True
                self.erros_semanticos.append(
                    f"[ERRO SEMÂNTICO] Variável '{identificador.lexema}' já declarada neste escopo na linha {identificador.linha}."
                )
                break
        
        inicializado = False

        # --- CHECAGEM SEMÂNTICA 2: VALIDAÇÃO DE TIPO NA INICIALIZAÇÃO ---
        if self.match("ASSIGN"):
            inicializado = True
            tipo_valor = self.expressao()
            
            if tipo_valor != "UNKNOWN" and tipo_valor != tipo:
                self.erros_semanticos.append(
                    f"[ERRO SEMÂNTICO] Variável '{identificador.lexema}' ({tipo}) sendo inicializada com valor do tipo {tipo_valor} na linha {identificador.linha}."
                )

        if not ja_declarada:
            self.tabela_simbolos.append({
                "nome":identificador.lexema,
                "tipo": tipo,
                "linha": identificador.linha,
                "inicializado": inicializado,
                "utilizado": False,
                "escopo": escopo_atual
            })

        #declaração de multiplas linhas 
        while self.match("COMMA"):
            identificador= self.consumir("IDENTIFIER","Esperado identificador")
            if identificador is None:
                break
            
            ja_declarada=False
            for s in self.tabela_simbolos:
                if s["nome"] == identificador.lexema and s["escopo"] == escopo_atual:
                    ja_declarada=True
                    self.erros_semanticos.append(
                        f"[ERRO SEMÂNTICO] Variável '{identificador.lexema}' já declarada neste escopo na linha {identificador.linha}."
                    )
                    break
            
            inicializado = False
            
            if self.match("ASSIGN"):
                inicializado=True
                tipo_valor = self.expressao()
            
                if tipo_valor != "UNKNOWN" and tipo_valor != tipo:
                        self.erros_semanticos.append(
                            f"[ERRO SEMÂNTICO] Variável '{identificador.lexema}' ({tipo}) sendo inicializada com valor do tipo {tipo_valor} na linha {identificador.linha}."
                        )
            
            if not ja_declarada:
                self.tabela_simbolos.append({
                    "nome":identificador.lexema,
                    "tipo": tipo,
                    "linha": identificador.linha,
                    "inicializado": inicializado,
                    "utilizado": False,
                    "escopo": escopo_atual
                })

        self.consumir(
            "SEMICOLON",
            "Esperado ';'"
        )

    # =====================================================
    # ATRIBUIÇÃO
    # =====================================================

    def atribuicao(self):
        ident = self.consumir("IDENTIFIER","Esperado identificador")
        if not ident:
            return

        self.consumir("ASSIGN","Esperado '='")

        tipo_valor = self.expressao()

        self.consumir("SEMICOLON","Esperado ';'")
        simbolo = self.buscar_simbolo(ident.lexema)
        
        #verifica se a variável existe
        if not simbolo:
            self.erros_semanticos.append(
                    f"[ERRO SEMÂNTICO] Tentativa de atribuição em variável não declarada: '{ident.lexema}' na linha {ident.linha}."
                )
            return
        
        #verifica se o tipo bate
        tipo_var = simbolo["tipo"]
        if tipo_valor != "UNKNOWN" and tipo_valor != tipo_var:
            self.erros_semanticos.append(
                f"[ERRO SEMÂNTICO] Variável '{ident.lexema}' ({tipo_var}) recebendo valor do tipo {tipo_valor} na linha {ident.linha}."
            )
        simbolo["inicializado"] = True

    # =====================================================
    # ATRIBUIÇÃO SEM ;
    # =====================================================

    def atribuicao_sem_ponto_virgula(self):
        ident = self.consumir("IDENTIFIER", "Esperando identificador")
        if not ident:
            return 

        self.consumir("ASSIGN","Esperado '='")

        tipo_valor = self.expressao()
        simbolo = self.buscar_simbolo(ident.lexema)
        
        #verifica se a variável existe
        if not simbolo:
            self.erros_semanticos.append(
                    f"[ERRO SEMÂNTICO] Tentativa de atribuição em variável não declarada: '{ident.lexema}' na linha {ident.linha}."
                )
            return
        
        #verifica se o tipo bate
        tipo_var = simbolo["tipo"]
        if tipo_valor != "UNKNOWN" and tipo_valor != tipo_var:
            self.erros_semanticos.append(
                f"[ERRO SEMÂNTICO] Variável '{ident.lexema}' ({tipo_var}) recebendo valor do tipo {tipo_valor} na linha {ident.linha}."
            )
        simbolo["inicializado"] = True
        

    # =====================================================
    # IF
    # =====================================================

    def if_statement(self):
        token_if = self.tokens[self.atual -1]
        self.consumir("LPAREN","Esperado '(' após if")

        tipo_condicao = self.expressao()
        
        if tipo_condicao != "UNKNOWN" and tipo_condicao != "BOOL_TYPE":
            self.erros_semanticos.append(
                f"[ERRO SEMÂNTICO] A condição do 'if' deve ser booleana, mas recebeu {tipo_condicao} na linha {token_if.linha}."
            )
            
        self.consumir("RPAREN","Esperado ')'")
        if self.consumir("LBRACE","Esperando '{'"):
            self.bloco()

        if self.match("ELSE"):
            if self.consumir("LBRACE","Esperando '{'"):
                self.bloco()

    # =====================================================
    # WHILE
    # =====================================================

    def while_statement(self):
        token_while = self.tokens[self.atual -1]
        self.consumir("LPAREN","Esperado '(' após while")

        tipo_condicao = self.expressao()

        if tipo_condicao != "UNKNOWN" and tipo_condicao != "BOOL_TYPE":
            self.erros_semanticos.append(
                f"[ERRO SEMÂNTICO] A condição do 'while' deve ser booleana, mas recebeu {tipo_condicao} na linha {token_while.linha}."
            )

        self.consumir("RPAREN","Esperado ')'")

        if self.consumir("LBRACE","Esperando '{'"):
            self.bloco()
        
    # =====================================================
    # FOR
    # =====================================================

    def for_statement(self):
        token_for= self.tokens[self.atual - 1]
        
        self.consumir("LPAREN","Esperado '(' após for")

        # inicialização
        if self.match("INT_TYPE"):
            self.declaracao()
        else:    
            if not self.verificar("SEMICOLON"):
                self.atribuicao_sem_ponto_virgula()
            self.consumir("SEMICOLON","Esperado ';'")

        # condição
        if not self.verificar("SEMICOLON"):
            tipo_condicao = self.expressao()
            
            if tipo_condicao != "UNKNOWN" and tipo_condicao != "BOOL_TYPE":
                self.erros_semanticos.append(
                    f"[ERRO SEMÂNTICO] A condição do 'for' deve ser booleana, mas recebeu {tipo_condicao} na linha {token_for.linha}."
                )

        self.consumir("SEMICOLON","Esperado ';'")

        # incremento
        if not self.verificar("RPAREN"):
            self.atribuicao_sem_ponto_virgula()

        self.consumir("RPAREN","Esperado ')'")
        
        if self.consumir("LBRACE","Esperando '{'"):
            self.bloco()

    # =====================================================
    # RETURN
    # =====================================================

    def return_statement(self):
        tipo_return = "VOID"
        if not self.verificar("SEMICOLON"):
            tipo_return = self.expressao()

        self.consumir("SEMICOLON","Esperado ';' após return")
        return tipo_return

    # =====================================================
    # EXPRESSÃO
    # =====================================================

    def expressao(self):
        if (
            self.verificar("SEMICOLON")
            or self.verificar("RPAREN")
            or self.verificar("EOF")
        ):

            token = self.analisaToken()

            self.erros.append(f"[ERRO SINTÁTICO] Linha {token.linha}: expressão esperada antes de '{token.lexema}'")
            self.avancar()
            return "UNKNOWN"

        return self.or_logico()

    # =====================================================
    # ||
    # =====================================================

    def or_logico(self):
        tipo_esq = self.and_logico()

        while self.match("OR"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.and_logico()
            
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != "BOOL_TYPE" or tipo_dir != "BOOL_TYPE":
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] O operador '||' exige booleanos, mas recebeu {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
            else:
                tipo_esq= "BOOL_TYPE"
        return tipo_esq

    # =====================================================
    # &&
    # =====================================================

    def and_logico(self):
        tipo_esq = self.igualdade()

        while self.match("AND"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.igualdade()
            
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != "BOOL_TYPE" or tipo_dir != "BOOL_TYPE":
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] O operador '&&' exige booleanos, mas recebeu {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
            else:
                tipo_esq = "BOOL_TYPE"
        return tipo_esq

    # =====================================================
    # == !=
    # =====================================================

    def igualdade(self):
        tipo_esq = self.comparacao()

        while self.match("EQUAL", "NOT_EQUAL"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.comparacao()
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != tipo_dir:
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] Operação inválida entre {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
            else:
                tipo_esq = "BOOL_TYPE"
        return tipo_esq

    # =====================================================
    # > >= < <=
    # =====================================================

    def comparacao(self):
        tipo_esq = self.termo()

        while self.match("GREATER","GREATER_EQUAL","LESS","LESS_EQUAL"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.termo()
            
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != tipo_dir:
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] Operação inválida entre {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
            else:
                tipo_esq= "BOOL_TYPE"
        return tipo_esq

    # =====================================================
    # + -
    # =====================================================

    def termo(self):
        tipo_esq = self.fator()

        while self.match("PLUS", "MINUS"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.fator()
            
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != tipo_dir:
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] Operação inválida entre {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
        return tipo_esq
    # =====================================================
    # * /
    # =====================================================

    def fator(self):
        tipo_esq = self.unario()

        while self.match("MULT", "DIV"):
            operador = self.tokens[self.atual-1]
            tipo_dir = self.unario()
            
            if tipo_esq == "UNKNOWN" or tipo_dir =="UNKNOWN":
                tipo_esq = "UNKNOWN"
                continue
            
            if tipo_esq != tipo_dir:
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] Operação inválida entre {tipo_esq} e {tipo_dir} na linha {operador.linha}.")
                tipo_esq="UNKNOWN"
        return tipo_esq
            

    # =====================================================
    # ! -
    # =====================================================

    def unario(self):
        if self.match("NOT", "MINUS"):
            operador = self.tokens[self.atual-1]
            tipo_operando = self.unario() # Chamada recursiva para pegar o lado direito
            
            # 1. Se já vier com erro, propaga o veneno
            if tipo_operando == "UNKNOWN":
                return "UNKNOWN"
            
            # 2. Checagem para o NOT (!)
            if operador.tipo == "NOT":
                if tipo_operando != "BOOL_TYPE":
                    self.erros_semanticos.append(
                        f"[ERRO SEMÂNTICO] Operador '!' exige um booleano, mas recebeu {tipo_operando} na linha {operador.linha}."
                    )
                    return "UNKNOWN"
                return "BOOL_TYPE"
            
            # 3. Checagem para o MINUS (-)
            elif operador.tipo == "MINUS":
                if tipo_operando not in ("INT_TYPE", "FLOAT_TYPE"):
                    self.erros_semanticos.append(
                        f"[ERRO SEMÂNTICO] Operador '-' exige um número, mas recebeu {tipo_operando} na linha {operador.linha}."
                    )
                    return "UNKNOWN"
                return tipo_operando # Mantém o tipo (ex: -INT continua sendo INT)

        # Se não for uma operação unária, simplesmente repassa para o primário 
        # e retorna DE VOLTA o que o primário descobrir.
        return self.primario()

    # =====================================================
    # PRIMÁRIOS
    # =====================================================

    def primario(self):
        token = self.analisaToken()
        # Se for um número inteiro
        if self.match("INT_LITERAL"):
            return "INT_TYPE"
            
        # Se for um decimal
        if self.match("FLOAT_LITERAL"):
            return "FLOAT_TYPE"

        # Se for texto ou char
        if self.match("STRING_LITERAL"):
            return "STRING_TYPE"
        if self.match("CHAR_LITERAL"):
            return "CHAR_TYPE"

        # Se for booleano
        if self.match("TRUE", "FALSE"):
            return "BOOL_TYPE"
        
        # SE FOR UMA VARIÁVEL: Aqui entra a Semântica!
        if self.match("IDENTIFIER"):
            simbolo = self.buscar_simbolo(token.lexema)
            if not simbolo:
                self.erros_semanticos.append(f"[ERRO SEMÂNTICO] Variável '{token.lexema}' não declarada na linha {token.linha}.")
                return "UNKNOWN" # Retorna tipo desconhecido para evitar quebrar o parser
            simbolo["utilizado"] = True
            if not simbolo["inicializado"]:
                print(f"[AVISO] Variável '{token.lexema}' usada sem ser inicializada na linha {token.linha}.")
            return simbolo["tipo"]
            
        if self.match("LPAREN"):
            tipo_exp= self.expressao()
            self.consumir("RPAREN", "Esperado')'")
            return tipo_exp

        self.erros.append(f"[ERRO SINTÁTICO] Expressão inválida perto de '{token.lexema}'")
        self.avancar()
        return "UNKNOWN"