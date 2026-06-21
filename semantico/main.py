from lexico import Lexer
from parser import Parser

def main():
    # =====================================================
    # LEITURA DO CÓDIGO
    # =====================================================
    try:
        with open("input.txt", "r", encoding="utf-8") as f:
            codigo = f.read()
    except FileNotFoundError:
        print("Arquivo 'input.txt' não encontrado.")
        return

    # =====================================================
    # LEXER
    # =====================================================
    lexer = Lexer(codigo)
    tokens, erros_lexicos = lexer.analisar()

    if erros_lexicos:
        print("\n===== ERROS LÉXICOS =====")
        for erro in erros_lexicos:
            print(erro)
        return # Interrompe se o léxico falhar

    # =====================================================
    # PARSER (AGORA COM SEMÂNTICA EMBUTIDA)
    # =====================================================
    parser = Parser(tokens)
    parser.parse() # Faz sintaxe e semântica ao mesmo tempo

    # =====================================================
    # EXIBIÇÃO DE RESULTADOS
    # =====================================================
    
    if parser.erros:
        print("\n===== ERROS SINTÁTICOS =====")
        for erro in parser.erros:
            print(erro)

    if parser.erros_semanticos:
        print("\n===== ERROS SEMÂNTICOS =====")
        for erro in parser.erros_semanticos:
            print(erro)
        
        avisos_uso = [s for s in parser.tabela_simbolos if not s["utilizado"]]
        if avisos_uso:
            print("\n===== AVISOS =====")
            for s in avisos_uso:
                print(f"[AVISO] A variável '{s['nome']}' ({s['tipo']}) foi declarada na linha {s['linha']} no escopo '{s['escopo']}', mas nunca foi utilizada.")

    # Exibe a tabela apenas se não houveram erros impeditivos
    if not parser.erros and not parser.erros_semanticos:
        print("\n===== ANÁLISE CONCLUÍDA COM SUCESSO =====")

    print("\n===== TABELA DE SÍMBOLOS =====")
    print(
        f"{'NOME':<15}"
        f"{'TIPO':<15}"
        f"{'LINHA':<10}"
        f"{'INICIALIZADO':<15}"
        f"{'UTILIZADO':<15}"
        f"{'ESCOPO':<15}"
    )
    print("-" * 85)

    for simbolo in parser.tabela_simbolos:
        # Usando .get() para evitar KeyError caso falte alguma chave
        print(
            f"{simbolo.get('nome', ''):<15}"
            f"{simbolo.get('tipo', '').replace('_TYPE', '').upper():<15}"
            f"{simbolo.get('linha', ''):<10}"
            f"{str(simbolo.get('inicializado', False)):<15}"
            f"{str(simbolo.get('utilizado', False)):<15}"
            f"{simbolo.get('escopo', ''):<15}"
        )

if __name__ == "__main__":
    main()