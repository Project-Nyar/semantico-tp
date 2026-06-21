# =====================================================
# DEFINIÇÕES
# =====================================================

KEYWORDS = {
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "for": "FOR",
    "return": "RETURN",

    "int": "INT_TYPE",
    "float": "FLOAT_TYPE",
    "char": "CHAR_TYPE",
    "void": "VOID",
    "bool": "BOOL_TYPE",
    "string": "STRING_TYPE",

    "true": "TRUE",
    "false": "FALSE"
}

OPERATORS = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "MULT",
    "/": "DIV",

    "=": "ASSIGN",

    "==": "EQUAL",
    "!=": "NOT_EQUAL",

    "<": "LESS",
    ">": "GREATER",
    "<=": "LESS_EQUAL",
    ">=": "GREATER_EQUAL",

    "&&": "AND",
    "||": "OR",

    "!": "NOT"
}

SEPARATORS = {
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    ";": "SEMICOLON",
    ",": "COMMA"
}

# =====================================================
# TOKEN
# =====================================================

class Token:
    def __init__(self, tipo, lexema, linha, coluna):
        self.tipo = tipo
        self.lexema = lexema
        self.linha = linha
        self.coluna = coluna

    def __repr__(self):
        return f"{self.tipo}({self.lexema})"


# =====================================================
# LEXER
# =====================================================

class Lexer:

    def __init__(self, texto):
        self.texto = texto
        self.atual = 0
        self.inicio = 0

        self.linha = 1
        self.coluna = 1

        self.tokens = []
        self.erros = []

    # =====================================================
    # UTILITÁRIOS
    # =====================================================

    def acabou(self):
        return self.atual >= len(self.texto)

    def peek(self):
        if self.acabou():
            return '\0'
        return self.texto[self.atual]

    def avancar(self):
        c = self.texto[self.atual]
        self.atual += 1

        if c == '\n':
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1

        return c

    def adicionar_token(self, tipo, lexema):
        self.tokens.append(Token(tipo, lexema, self.linha, self.coluna))

    def erro(self, msg):
        self.erros.append(f"[ERRO LÉXICO] {msg} (linha {self.linha}, coluna {self.coluna})")

    # =====================================================
    # CORE
    # =====================================================

    def scan_token(self):

        c = self.avancar()
        self.inicio = self.atual - 1

        # -------------------------
        # ignorar espaços
        # -------------------------
        if c in " \t\r\n":
            return

        # =====================================================
        # IDENTIFICADOR / KEYWORD
        # =====================================================

        if c.isalpha() or c == "_":
            while not self.acabou() and (self.peek().isalnum() or self.peek() == "_"):
                self.avancar()

            lexema = self.texto[self.inicio:self.atual]

            tipo = KEYWORDS.get(lexema, "IDENTIFIER")

            self.tokens.append(Token(tipo, lexema, self.linha, self.coluna))
            return

        # =====================================================
        # NÚMEROS
        # =====================================================

        if c.isdigit():
            while not self.acabou() and self.peek().isdigit():
                self.avancar()

            # float
            if not self.acabou() and self.peek() == '.':
                self.avancar()

                if self.acabou() or not self.peek().isdigit():
                    self.erro("Número decimal inválido")
                    return

                while not self.acabou() and self.peek().isdigit():
                    self.avancar()

                lexema = self.texto[self.inicio:self.atual]
                self.tokens.append(Token("FLOAT_LITERAL", lexema, self.linha, self.coluna))
                return

            lexema = self.texto[self.inicio:self.atual]
            self.tokens.append(Token("INT_LITERAL", lexema, self.linha, self.coluna))
            return

        # =====================================================
        # STRING
        # =====================================================

        if c == '"':
            while not self.acabou() and self.peek() != '"':
                if self.peek() == '\n':
                    self.erro("String não terminada")
                    return
                self.avancar()

            if self.acabou():
                self.erro("String não terminada")
                return

            self.avancar()  # fecha "
            lexema = self.texto[self.inicio:self.atual]

            self.tokens.append(Token("STRING_LITERAL", lexema, self.linha, self.coluna))
            return

        # =====================================================
        # CHAR
        # =====================================================

        if c == "'":
            if self.acabou():
                self.erro("Char não terminado")
                return

            self.avancar()

            if self.acabou() or self.peek() != "'":
                self.erro("Char inválido")
                return

            self.avancar()

            lexema = self.texto[self.inicio:self.atual]
            self.tokens.append(Token("CHAR_LITERAL", lexema, self.linha, self.coluna))
            return

        # =====================================================
        # COMENTÁRIOS
        # =====================================================

        if c == "/":
            if not self.acabou():

                # comentário linha
                if self.peek() == "/":
                    while not self.acabou() and self.peek() != "\n":
                        self.avancar()
                    return

                # comentário bloco
                if self.peek() == "*":
                    self.avancar()

                    while not self.acabou():
                        if self.peek() == "*" and self.atual + 1 < len(self.texto) and self.texto[self.atual + 1] == "/":
                            self.avancar()
                            self.avancar()
                            return
                        self.avancar()

                    self.erro("Comentário não fechado")
                    return

        # =====================================================
        # OPERADORES (2 chars primeiro)
        # =====================================================

        if self.atual < len(self.texto):
            dois = self.texto[self.atual - 1:self.atual + 1]

            if dois in OPERATORS:
                self.avancar()
                self.tokens.append(Token(OPERATORS[dois], dois, self.linha, self.coluna))
                return

        # 1 char operador
        if c in OPERATORS:
            self.tokens.append(Token(OPERATORS[c], c, self.linha, self.coluna))
            return

        # =====================================================
        # SEPARADORES
        # =====================================================

        if c in SEPARATORS:
            self.tokens.append(Token(SEPARATORS[c], c, self.linha, self.coluna))
            return

        # =====================================================
        # ERRO
        # =====================================================

        self.erro(f"Símbolo inválido '{c}'")

    # =====================================================
    # ANÁLISE
    # =====================================================

    def analisar(self):
        while not self.acabou():
            self.scan_token()

        self.tokens.append(Token("EOF", "", self.linha, self.coluna))

        return self.tokens, self.erros