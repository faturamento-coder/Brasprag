# Central Brasprag — Sistema Web

Sistema web (Flask + banco de dados) para substituir o app desktop antigo.
Login, permissões por perfil, formulários criados dentro do próprio sistema,
respostas centralizadas e visíveis para toda a equipe, exportação em CSV e anexos.

---

## 1. Rodando no seu computador (para testar agora)

Pré-requisitos: Python 3.10 ou mais novo instalado.

```bash
# 1. Entre na pasta do projeto
cd brasprag_web

# 2. Crie um ambiente virtual (recomendado)
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode o sistema
python app.py
```

Agora abra o navegador em **http://localhost:5000**

Na primeira execução, o sistema cria o banco de dados automaticamente
(`brasprag.db`) e já vem com os mesmos usuários do app antigo:

| Usuário       | Senha  | Perfil         |
|---------------|--------|----------------|
| admin         | 123456 | Administrador  |
| operacional   | 123456 | Operacional    |
| financeiro    | 123456 | Financeiro     |

**Troque essas senhas assim que possível**, pela tela Configurações → Usuários.

---

## 2. Para outras pessoas da equipe acessarem também

Enquanto o sistema roda só no seu computador (`python app.py`), só você acessa.
Para outras pessoas entrarem pelo navegador delas, o sistema precisa estar
"no ar" em algum lugar acessível pela rede. Três caminhos, do mais simples ao
mais robusto:

### Opção A — Rede local do escritório (grátis, mais simples)
Se todo mundo estiver na mesma rede Wi-Fi/cabo do escritório, rode o sistema
no seu computador e descubra o IP da máquina (`ipconfig` no Windows, `ifconfig`
no Mac/Linux). As demais pessoas acessam por `http://SEU-IP:5000`.
Limitação: seu computador precisa ficar ligado, e só funciona dentro da rede.

### Opção B — Hospedagem em nuvem (recomendado): Render ou Railway

O código já vem pronto para essas duas plataformas (`Procfile`, `runtime.txt`,
variáveis de ambiente configuráveis). Passo a passo:

#### Passo 1 — Colocar o código no GitHub
As plataformas de hospedagem puxam o código direto de um repositório GitHub.
1. Crie uma conta em [github.com](https://github.com) (se ainda não tiver).
2. Crie um repositório novo (pode ser privado), ex: `central-brasprag`.
3. No seu computador, dentro da pasta `brasprag_web`, rode:
   ```bash
   git init
   git add .
   git commit -m "Central Brasprag - versão inicial"
   git branch -M main
   git remote add origin https://github.com/SEU-USUARIO/central-brasprag.git
   git push -u origin main
   ```

#### Passo 2 — Deploy no Render
1. Crie uma conta em [render.com](https://render.com) (dá para entrar direto com GitHub).
2. Clique em **New +** → **Web Service**.
3. Conecte o repositório `central-brasprag`.
4. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Em **Environment Variables**, adicione:
   - `SECRET_KEY` → qualquer texto longo e aleatório (ex: gere um em
     [randomkeygen.com](https://randomkeygen.com))
6. **Importante — persistência de dados:** na aba **Disks**, adicione um disco
   persistente (ex: 1 GB, ~US$0,25/mês), montado em `/var/data`. Depois, volte
   em Environment Variables e adicione:
   - `DATABASE_URL` → `sqlite:////var/data/brasprag.db`
   - `UPLOAD_FOLDER` → `/var/data/uploads`
7. Clique em **Create Web Service**. Em alguns minutos, o Render te dá um link
   tipo `https://central-brasprag.onrender.com` — esse é o endereço que você
   compartilha com a equipe.

Sem o disco persistente (passo 6), o sistema funciona normalmente, mas os
dados salvos (usuários criados, respostas de formulário, anexos) podem ser
perdidos quando o serviço reiniciar. Vale a pena configurar desde o início.

#### Passo 2 (alternativa) — Deploy no Railway
1. Crie uma conta em [railway.app](https://railway.app) com GitHub.
2. **New Project** → **Deploy from GitHub repo** → escolha `central-brasprag`.
3. O Railway detecta o `Procfile` automaticamente.
4. Em **Variables**, adicione `SECRET_KEY` (mesmo processo do Render).
5. Para persistência, adicione um **Volume** (Settings → Volumes), monte em
   `/data`, e defina as variáveis `DATABASE_URL=sqlite:////data/brasprag.db`
   e `UPLOAD_FOLDER=/data/uploads`.
6. O Railway gera uma URL pública automaticamente em **Settings → Networking →
   Generate Domain**.

#### Sobre trocar para Postgres (opcional, mais robusto)
Tanto Render quanto Railway oferecem banco Postgres gerenciado (com camada
gratuita). Se preferir usar Postgres em vez de SQLite + disco:
1. Crie o banco Postgres na plataforma escolhida.
2. Copie a "Connection String" / "Internal Database URL" fornecida.
3. Cole ela na variável de ambiente `DATABASE_URL` do seu Web Service.
O código já detecta e ajusta o formato da URL automaticamente — não precisa
mexer em nada além disso. Nesse caso, você ainda precisa de um disco/volume
só para a pasta `uploads` (anexos), já que o banco fica fora do disco do app.


### Opção C — Servidor próprio / VPS
Se a empresa já tem (ou vai contratar) um servidor próprio, o sistema roda com
**gunicorn** por trás de um **nginx**, com HTTPS (certificado grátis via
Let's Encrypt). Mais trabalho de configuração, mas controle total.

Em qualquer uma das opções B ou C, o ideal é trocar o banco de `SQLite` (arquivo
`brasprag.db`, bom para começar) por **PostgreSQL** quando o uso crescer — o
código já está pronto para isso, bastando trocar a variável de ambiente
`DATABASE_URL`.

---

## 3. Como usar o sistema

### Criar um formulário novo
Configurações → Formulários → preencha nome e descrição → "Criar Formulário".
Você é levado direto para adicionar os campos. Depois, libere o acesso para o
perfil desejado em Configurações → Perfis e Permissões.

### Ver e buscar respostas enviadas
Dentro de cada formulário (menu lateral), clique em "Ver respostas salvas".
Dá para buscar por protocolo ou conteúdo, e exportar tudo em CSV (abre no Excel).

### Cadastrar usuários e perfis
Configurações → Usuários (para pessoas) e Perfis e Permissões (para definir o
que cada perfil pode acessar). Você pode criar perfis novos além dos três
originais (Administrador, Operacional, Financeiro).

### Anexos
Quando um campo é do tipo "Anexo", o arquivo enviado fica guardado na pasta
`uploads/<protocolo>/` e pode ser baixado a qualquer momento pela tela de
respostas.

---

## 4. O que mudou em relação ao app desktop antigo

- Senhas agora ficam criptografadas no banco (antes ficavam em texto puro).
- Qualquer pessoa com o link e permissão acessa pelo navegador — não precisa
  mais instalar nada na máquina de cada usuário.
- Dá para criar quantos formulários quiser, não só os três originais.
- Financeiro e BI/Indicadores já mostram dados reais (pendências financeiras
  e gráficos), em vez de telas vazias.
- Proteção contra ataques CSRF em todos os formulários.

## 5. Próximos passos sugeridos

- Trocar as senhas padrão antes de liberar para a equipe.
- Definir uma `SECRET_KEY` própria (variável de ambiente) antes de hospedar.
- Escolher onde hospedar (opções B ou C acima) — posso ajudar a configurar.
- Se o volume de dados crescer bastante, migrar de SQLite para PostgreSQL
  (é só trocar a variável `DATABASE_URL`, o código já suporta).
- Validações de formato (e-mail, CNPJ/CPF) podem ser adicionadas nos campos
  conforme a necessidade.
