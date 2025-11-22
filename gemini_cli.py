import os
import sys
import google.generativeai as genai

# --- CONFIGURAÇÃO ---
# Recupera a chave das variáveis de ambiente
API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("\n❌ Erro Crítico: Variável GEMINI_API_KEY não encontrada.")
    print("Configure com: export GEMINI_API_KEY='sua_chave'")
    sys.exit(1)

genai.configure(api_key=API_KEY)

# Função auxiliar para gerar e exibir a resposta
def generate_response(chat, prompt, file_path=None, save_changes=False):
    
    # 1. Ajuste do Prompt para Salvamento
    # Se a flag --save estiver ativa, forçamos a IA a produzir APENAS o código.
    original_prompt = prompt
    if save_changes and file_path:
        # Instrução CRÍTICA para a IA: 
        # Força a saída a ser o conteúdo do arquivo, sem explicações ou formatação markdown (```)
        prompt = (
            "A seguir, você receberá um código para análise e um pedido de modificação. "
            "Sua resposta DEVE conter APENAS o código corrigido/modificado. "
            "NÃO adicione introduções, explicações, comentários, ou formatação de bloco de código (```). "
            "Forneça APENAS o conteúdo final que deve ser escrito no arquivo."
            f"\n\n### INSTRUÇÃO ORIGINAL: {original_prompt}"
        )
        # O prompt original já contém o código do arquivo anexado.
        
    full_response_text = ""
    print("\n(Gemini): ", end="")
    
    try:
        # stream=True faz o efeito de digitação
        response = chat.send_message(prompt, stream=True)
        
        # 2. Buffering (Captura a resposta inteira enquanto exibe)
        for chunk in response:
            text_chunk = chunk.text
            print(text_chunk, end="", flush=True)
            full_response_text += text_chunk
            
        print("\n" + "-"*30)
        
        # 3. LÓGICA DE SALVAMENTO (Se o usuário usou a flag --save)
        if save_changes and file_path:
            
            if full_response_text.strip():
                
                # MELHOR PRÁTICA: FAZER BACKUP DO ARQUIVO ORIGINAL
                try:
                    backup_path = file_path + ".bak"
                    
                    if os.path.exists(file_path):
                        # Renomeia o original para .bak
                        os.rename(file_path, backup_path)
                        print(f"   Backup anterior salvo como '{backup_path}'.")
                    
                    # Escreve a nova resposta (agora só código) no arquivo original
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(full_response_text)
                        
                    print(f"✅ Arquivo salvo com sucesso em '{file_path}'.")

                except Exception as file_error:
                    print(f"❌ Erro ao manipular o arquivo: {file_error}")
            else:
                print("⚠️ Aviso: A resposta da IA estava vazia. Nenhuma alteração foi salva.")
        
    except Exception as e:
        print(f"❌ Erro na comunicação: {e}")


def main():
    # --- CONFIGURAÇÃO DE MODELO ---
    model_name = 'gemini-2.5-flash'
    
    # 1. Verifica e remove a flag --pro (para usar o modelo mais inteligente)
    is_pro = '--pro' in sys.argv
    if is_pro:
        model_name = 'gemini-2.5-pro'
        sys.argv.remove('--pro')

    print(f"\n🤖 Gemini CLI (Modelo: {model_name})")
    
    # 2. Inicia o modelo e o chat
    try:
        model = genai.GenerativeModel(model_name)
        chat = model.start_chat(history=[])
    except Exception as e:
        print(f"\n❌ Erro ao iniciar modelo: {e}")
        return

    # --- LÓGICA DE ARGUMENTOS DE LINHA DE COMANDO ---
    
    # Caso 1: Uso Direto (gemini "pergunta" [--file arquivo] [--save])
    if len(sys.argv) > 1:
        
        # 3. Detecta a flag --save (para escrita de arquivo)
        save_changes = '--save' in sys.argv
        if save_changes:
            sys.argv.remove('--save')
        
        # 4. Detecta a flag --file (para leitura de arquivo)
        file_path = None
        if '--file' in sys.argv:
            file_index = sys.argv.index('--file')
            
            if file_index + 1 < len(sys.argv):
                file_path = sys.argv[file_index + 1]
                
                # Remove a flag e o caminho do arquivo dos argumentos restantes
                sys.argv.pop(file_index + 1)
                sys.argv.pop(file_index)
            else:
                print("\n❌ Erro: O argumento --file requer um caminho de arquivo.")
                return

        prompt = " ".join(sys.argv[1:])
        
        # 5. Lê o arquivo se a flag --file foi usada
        file_content = ""
        if file_path:
            try:
                # Lê o conteúdo do arquivo
                with open(file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                print(f"✅ Conteúdo de '{file_path}' ANEXADO ao prompt.")
                
                # Estrutura o prompt para que a IA saiba que é análise de código
                # O prompt final será montado em generate_response
                prompt = f"**ANALISE ESTE CÓDIGO:**\n---\n{file_content}\n---\n**PEDIDO:** {prompt}"
                
            except FileNotFoundError:
                print(f"❌ Erro: Arquivo '{file_path}' não encontrado. Verifique o caminho.")
                return

        # 6. Executa a geração de conteúdo
        generate_response(chat, prompt, file_path, save_changes)
        return

    # Caso 2: Chat Interativo (Não suporta --file ou --save no modo interativo)
    print("Digite 'sair' para encerrar.")
    while True:
        prompt = input("\n(Você): ")
        if prompt.lower() in ['sair', 'exit', 'quit']:
            break
        if not prompt.strip():
            continue
            
        generate_response(chat, prompt)

if __name__ == "__main__":
    main()