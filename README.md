# GestAtivos

Sistema web de gestão de ativos (equipamentos) com QR Code, histórico e relatórios.
Projeto Integrador de Análise e Desenvolvimento de Sistemas (EAD), projeto de software aplicado.

**Autor:** Rodrigo Vitor Gomes da Silva (matrícula 2025132086)
**Interessado:** Origem Energia (Pilar)

## O problema

O controle de equipamentos era feito em planilhas, sem histórico de movimentações e manutenções, sem responsável por
local e com relatórios montados à mão. O GestAtivos centraliza esse controle e identifica cada bem por QR Code.

## Funcionalidades

- Login com três perfis: **Administrador**, **Gestor** (somente consulta e relatórios) e **Técnico** (cadastra e movimenta).
- Cadastro, edição, consulta e baixa de ativos (patrimônio único).
- Categorias, locais e usuários, gerenciados em `/admin/`.
- **QR Code** por ativo e página de etiqueta pronta para impressão.
- **Movimentações** com origem, destino, usuário, data e hora (atualizam o local atual).
- **Manutenções** preventivas e corretivas, com custo e conclusão.
- **Histórico** cronológico de cada ativo.
- Busca e filtros (patrimônio, série, descrição, categoria, local, status) e exportação **CSV**.
- **Painel** com indicadores: total, em manutenção, sem responsável e garantias a vencer.

Regras de negócio: patrimônio único; destino diferente da origem; ativo baixado não é movimentado nem recebe manutenção.

## Como executar

Requisitos: Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # dados FICTÍCIOS de demonstração (opcional)
python manage.py runserver
```

Acesse http://127.0.0.1:8000/. Usuários de demonstração (senha `gestativos123`): `admin`, `gestor` e `tecnico`.
Altere essas senhas antes de qualquer uso real.

## Testes

```bash
python manage.py test
```

Os testes cobrem regras de negócio (movimentação, manutenção, baixa, garantia), permissões por perfil, busca,
exportação CSV e geração do QR Code.

## Estrutura

```
config/             configurações do projeto Django
ativos/models.py    Perfil, Categoria, Local, Ativo, Movimentacao, Manutencao
ativos/views.py     painel, lista, detalhe, cadastro, movimentação, manutenção, QR Code
ativos/permissions.py  controle de acesso por perfil
ativos/templates/   telas (Bootstrap 5)
ativos/tests.py     testes automatizados
```

## Dados e privacidade

O repositório contém apenas dados fictícios. Não publique dados reais da empresa.
