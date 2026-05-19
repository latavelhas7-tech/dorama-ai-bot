# DoramaAI Bot — Guia Completo (Versao Standalone)

Bot do Telegram para a plataforma DoramaAI com monetizacao via propaganda + VIP.

**VERSAO CORRIGIDA** — funciona 100% standalone, sem necessidade de API externa.

## Funcionalidades

- **Lip-sync com D-ID** — Yuna e personagens FALAM com boca mexendo em todos os videos
- **Catalogo de 5 doramas** com 6 episodios cada, todos gerados por IA
- **Videos cinematograficos** com efeito Ken Burns (zoom+pan) como fallback
- **Narracao por voz** em 14 idiomas via gTTS
- **Boas-vindas com presenca** — Yuna se apresenta com lip-sync + texto elegante
- **Episodio 1 GRATIS** de cada dorama com video + voz + tudo desbloqueado
- **Sinopses longas de romance intenso** — historias detalhadas e envolventes
- **Botoes intuitivos** com emojis em todo o menu
- **Area VIP** sem propaganda, conteudo exclusivo
- **Pagamentos**: PIX e Toncoin (Tonkeeper)
- **Comprovantes**: usuario envia foto/texto, admin e notificado automaticamente
- **Broadcast** para todos os usuarios
- **Propagandas configuraveis** via /addad
- **Dados locais** — sem depender de API externa (subscribers salvos em JSON)

## Mudancas nesta versao

1. **Sem API externa** — todos os dados (doramas, episodios, subscribers) sao gerenciados localmente
2. **Sem erro "usuario nao encontrado"** — registro funciona localmente, sem depender de servidor
3. **Videos para todos os episodios** — nao apenas para o Ep 1 ou VIP
4. **Boas-vindas integradas** — foto da Yuna com introducao criativa no caption + audio de boas-vindas
5. **Nova introducao criativa** — texto e audio renovados com descricao completa do bot
6. **Subscribers persistidos** — salvos em arquivo JSON para sobreviver a reinicializacoes

## Configurar localmente

1. Copie o arquivo de configuracao:
   ```bash
   cp .env.example .env
   ```

2. Edite o `.env` com seus dados reais.

3. Instale as dependencias:
   ```bash
   pip install -r requirements.txt
   ```

4. Instale o ffmpeg (necessario para geracao de videos):
   ```bash
   # Ubuntu/Debian
   sudo apt install -y ffmpeg

   # MacOS
   brew install ffmpeg
   ```

5. Rode o bot:
   ```bash
   python main.py
   ```

## Rodar 24h no Render.com (GRATIS)

1. Crie uma conta em https://render.com
2. Clique em **New > Background Worker**
3. Conecte seu repositorio GitHub com os arquivos do bot
4. Configure as variaveis de ambiente:
   - `TELEGRAM_BOT_TOKEN` — token do @BotFather
   - `TELEGRAM_ADMIN_ID` — seu ID do Telegram
   - `DID_API_KEY` — sua API key do D-ID (https://studio.d-id.com/account)
   - `PIX_KEY` — sua chave PIX
   - `TONCOIN_ADDRESS` — seu endereco Tonkeeper
5. Build command: `pip install -r requirements.txt && apt-get update && apt-get install -y ffmpeg`
6. Start command: `python main.py`
7. Clique em **Create Worker** — roda 24h gratuitamente!

## Comandos do Bot

### Publico
- `/start` — Menu principal com boas-vindas da Yuna

### Administrador
- `/broadcast <msg>` — Envia mensagem para todos
- `/setvip <telegram_id> true/false` — Ativa/desativa VIP
- `/setpix <chave>` — Define chave PIX
- `/settoncoin <endereco>` — Define endereco Toncoin
- `/addad <texto> | <url> | <label>` — Adiciona propaganda
- `/stats` — Estatisticas completas
- `/vozdemo` — Demo de todas as vozes
- `/adminhelp` — Lista de comandos

## Fluxo de pagamento VIP

1. Usuario clica em **Assinar VIP**
2. Bot exibe chave PIX e endereco Toncoin
3. Usuario paga e envia o comprovante (foto ou texto)
4. Admin recebe notificacao automatica
5. Admin usa `/setvip <id> true` para ativar
6. Usuario recebe confirmacao e acesso VIP por 30 dias

## Monetizacao com propaganda

- Episodios gratuitos (2-3) mostram uma propaganda antes do conteudo
- Usuario pode pular apos ver a propaganda
- Admin adiciona propagandas com /addad
- Membros VIP nao veem propaganda nenhuma

## Estrutura dos Doramas

| # | Titulo | Genero | Episodios |
|---|--------|--------|-----------|
| 1 | Desejo Proibido | Romance Historico | 6 |
| 2 | Noite de Segredos | Thriller Romantico | 6 |
| 3 | Dragao e Fenix | Acao / Fantasia | 6 |
| 4 | Amnesia do Coracao | Drama / Romance | 6 |
| 5 | Executiva de Seda | Romance Corporativo | 6 |

- **Ep 1**: GRATIS completo com video + voz + imagens
- **Ep 2-3**: Gratis com propaganda antes
- **Ep 4-6**: Exclusivo VIP
