# 💇 Agenda Lah! — Sistema Inteligente de Agendamentos Online

Aplicação web full-stack desenvolvida em **Python** e **Streamlit** para gestão de agendamentos de serviços. O sistema combina regras de negócio determinísticas em **SQLite** (com controle de concorrência transacional) a um pipeline híbrido de Processamento de Linguagem Natural (**NLTK** + **LLM via Groq**) que alimenta a **Lah**, assistente virtual capaz de compreender solicitações em linguagem natural, cruzar disponibilidades e sugerir encaixes reais na agenda.

---

## 📋 Sumário

1. [Arquitetura e Stack Tecnológica](#-arquitetura-e-stack-tecnológica)
2. [Regras de Negócio e Motor de Agenda](#-regras-de-negócio-e-motor-de-agenda)
3. [Instalação e Execução Local](#-instalação-e-execução-local)
4. [Variáveis de Ambiente](#-variáveis-de-ambiente)
5. [Guia do Administrador (Setup e Gestão)](#-guia-do-administrador-setup-e-gestão)
6. [Guia do Usuário (Como Realizar Agendamentos)](#-guia-do-usuário-como-realizar-agendamentos)
7. [Modelo de Dados (SQLite)](#-modelo-de-dados-sqlite)

---

## 🏗️ Arquitetura e Stack Tecnológica

O projeto foi desenhado sob o princípio de **separação entre interpretação e fonte da verdade**: a IA nunca decide disponibilidade nem inventa horários; ela apenas traduz a intenção do cliente e humaniza a resposta extraída diretamente do banco de dados.

* **Frontend & Camada de Aplicação:** `Streamlit` (gerenciamento de estado via `st.session_state`, formulários reativos e interface conversacional).
* **Banco de Dados & Concorrência:** `SQLite3` (`salao.db`) operando em modo *autocommit* com bloqueio explícito (`BEGIN IMMEDIATE`) no momento da reserva para prevenir *race conditions* e duplo agendamento.
* **Pipeline de IA / PLN (Assistente Lah):**
  1. **Triagem Léxica (`NLTK`):** Tokenização, remoção de *stopwords* (preservando negações e intensificadores) e radicalização (`RSLPStemmer`) para classificar intenções rápidas (`saudacao`, `ligar`, `ocupado`, `duracao`, `sem_horario`).
  2. **Extração Estruturada (`Groq API` — `openai/gpt-oss-120b`):** Converte linguagem natural (ex.: *"quero sobrancelha sexta ou sábado às 10h"*) em JSON tipado contendo serviço, profissional, datas ISO-8601 e horário.
  3. **Motor Determinístico (`Python` / `SQLite`):** Cruza as lacunas livres dos profissionais com a duração do serviço solicitado.
  4. **Geração de Resposta (`Groq API`):** Reescreve de forma cordial os horários reais retornados pelo banco e renderiza botões interativos de confirmação.
* **Segurança:** Senhas armazenadas com derivação criptográfica `PBKDF2-HMAC-SHA256` (200.000 iterações + *salt* aleatório de 16 bytes) e comparação em tempo constante (`hmac.compare_digest`).

---

## ⚙️ Regras de Negócio e Motor de Agenda

* **Expediente Padrão:** Segunda a sábado (`DIAS_ABERTOS = {0..5}`), das `09:00` (`540 min`) às `18:00` (`1080 min`), com grade de `30 minutos` (`PASSO = 30`).
* **Janela de Agendamento:** Até `60 dias` à frente (`DIAS_A_FRENTE = 60`). Horários já decorridos no dia atual são filtrados automaticamente.
* **Encaixe por Duração:** Um horário só é oferecido se a duração integral do serviço couber dentro de uma lacuna contínua da agenda do profissional.
* **Classificação Inteligente de Indisponibilidade:**
  * `ok`: Há vaga exatamente na data e horário solicitados.
  * `ocupado`: O horário exato está indisponível, mas existem outros horários livres na mesma data.
  * `nao_cabe`: Existem janelas livres na data, porém menores que a duração do serviço.
  * `sem_horario`: Agenda totalmente preenchida nas datas solicitadas (o sistema sugere automaticamente as próximas vagas nos próximos 14 dias).
  * `encerrado`: O expediente do dia atual já terminou.

---

## 🚀 Instalação e Execução Local

### Pré-requisitos
* Python **3.10+**
* Chave de API da [Groq](https://console.groq.com/) (opcional para o formulário tradicional, obrigatória para o funcionamento da assistente virtual).

### Passo a passo

```bash
# 1. Clone o repositório e acesse a pasta do projeto
git clone <url-do-repositorio>
cd agenda-lah

# 2. Crie e ative um ambiente virtual
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

# 3. Instale as dependências
pip install streamlit groq nltk python-dotenv

# 4. Configure o arquivo .env na raiz do projeto
cp .env.example .env  # ou crie manualmente conforme a seção abaixo

# 5. Inicie a aplicação
streamlit run app.py
```

> **Nota:** Na primeira execução, o banco `salao.db`, o usuário administrador padrão, os serviços iniciais (*Corte de cabelo*, *Unhas*, *Sobrancelha*, *Micro em sobrancelhas*) e os pacotes do NLTK (`stopwords` e `rslp`) são inicializados automaticamente.

---

## 🔐 Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto (ou configure no painel do provedor de hospedagem, como Render/Railway):

| Variável | Obrigatória | Valor Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `GROQ_API_KEY` | Sim (para o chat) | — | Chave de autenticação da API Groq para extração de pedidos e redação da assistente. |
| `SALAO_TELEFONE` | Não | `(11) 99999-9999` | Telefone exibido como fallback quando não há vagas ou a IA está indisponível. |
| `SALAO_DEBUG` | Não | `1` | Quando `1`, exibe detalhes técnicos de exceções da API Groq na interface. Use `0` em produção. |

---

## 🛠️ Guia do Administrador (Setup e Gestão)

O sistema possui um perfil administrativo exclusivo para configurar a operação antes de liberar o agendamento aos clientes.

### 1. Acesso ao Painel Admin
* **E-mail padrão:** `admin@salao.com`
* **Senha padrão:** `admin123`
* Na tela inicial, acesse a aba **Entrar**, informe as credenciais acima e clique em **Entrar**.

### 2. Fluxo Obrigatório de Configuração Inicial
Para que um serviço apareça disponível aos clientes, ele precisa estar vinculado a pelo menos um profissional ativo. Siga a ordem abaixo nas abas do **Painel do administrador**:

1. **Aba `Profissionais`:**
   * Informe o nome do profissional e clique em **Cadastrar**.
   * Caso um profissional deixe a equipe, utilize **Desativar** (soft-delete: preserva todo o histórico de atendimentos passados).
2. **Aba `Serviços`:**
   * O banco já inicia com 4 serviços padrão de 30 minutos.
   * Para criar novos, informe o **Nome do serviço** e a **Duração (minutos)** (em múltiplos de 30, de 30 a 480 min) e clique em **Cadastrar**.
3. **Aba `Quem faz o quê` (Vínculo de Competências):**
   * Selecione o **Profissional** no menu suspenso.
   * Marque todos os **Serviços que realiza** no campo de múltipla escolha.
   * Clique em **Salvar**. *(Sem este vínculo, o profissional não receberá agendamentos).*
4. **Aba `Agenda`:**
   * Selecione qualquer data para visualizar a grade completa de todos os profissionais, incluindo telefone do cliente, status e motivo de eventuais cancelamentos.
   * O administrador pode cancelar qualquer agendamento futuro clicando em **Cancelar** e preenchendo a justificativa obrigatória (mínimo de 5 caracteres), liberando a vaga imediatamente.

---

## 📅 Guia do Usuário (Como Realizar Agendamentos)

O sistema oferece três formas de acesso na tela inicial e dois fluxos distintos para reservar horários.

### 1. Formas de Acesso
* **Criar conta de cliente:** Cadastro rápido com *Nome*, *E-mail*, *Senha (mín. 6 caracteres)* e *Telefone (opcional)*. Permite acompanhar **Próximos agendamentos** e **Histórico** completo na aba *Meus agendamentos*.
* **Entrar:** Acesso direto para clientes já cadastrados.
* **Continuar sem conta (Modo Convidado):** Não exige senha. Basta preencher **Seu nome** e **Telefone com DDD** no menu lateral esquerdo antes de confirmar qualquer reserva. Ao concluir, o sistema gera um **Número de Agendamento (`nº`)** que, combinado ao telefone, permite consultar ou cancelar o horário na aba *Consultar/cancelar*.

### 2. Opção A — Agendamento via Assistente Virtual (`Assistente`)
Ideal para quem busca rapidez ou flexibilidade de datas:
1. No menu lateral, selecione **Assistente**.
2. Escreva naturalmente o que precisa, informando serviço, dias de preferência, horário ou profissional.
   * *Exemplos:*
     * `"Quero fazer sobrancelha sexta ou sábado às 10h"`
     * `"Tem horário para corte de cabelo amanhã à tarde com qualquer profissional?"`
3. A **Lah** acumula o contexto entre mensagens (você pode dizer primeiro o serviço e depois escolher o dia), consulta o banco em tempo real e exibe **botões interativos** com as melhores opções (`📅 DD/MM às HH:MM · Profissional`).
4. Clique diretamente no botão do horário desejado para efetivar a reserva.

### 3. Opção B — Agendamento Tradicional (`Agendar`)
Ideal para navegação visual passo a passo:
1. No menu lateral, selecione **Agendar**.
2. Escolha o **Profissional** desejado ou selecione **`🎲 Profissional aleatório`** (o sistema exibirá todos os horários livres da equipe e sorteará automaticamente um profissional disponível no momento da confirmação).
3. Selecione o **Serviço** (exibido com sua respectiva duração).
4. Escolha a **Data** no calendário.
5. Selecione um dos **Horários** disponíveis e clique em **Confirmar agendamento**.

### 4. Consulta e Cancelamento pelo Cliente
* **Clientes logados:** Acessam **Meus agendamentos** no menu lateral, clicam em **Cancelar** no item desejado e informam o motivo (mínimo 5 caracteres).
* **Convidados (sem conta):** Acessam **Consultar/cancelar**, informam o **Número do agendamento** e o **Telefone** utilizado na reserva para visualizar ou cancelar.

---

## 🗄️ Modelo de Dados (SQLite)

```text
usuarios (id, nome, email, senha, perfil ['admin'|'cliente'|'convidado'], telefone)
funcionarios (id, nome, ativo)
servicos (id, nome, duracao_min, ativo)
funcionario_servico (funcionario_id, servico_id)
agendamentos (id, cliente_id, funcionario_id, servico_id, data, inicio_min, fim_min, status, criado_em, motivo_cancelamento, cancelado_em)
```