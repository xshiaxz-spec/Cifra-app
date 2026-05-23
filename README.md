# CifrasIF — Sistema de Cifras para Violão
## Instituto Federal · Desenvolvido por xshiaxz

---

## 📦 Dependências do Backend

```
flask>=3.0.0
flask-sqlalchemy>=3.1.0
flask-cors>=4.0.0
flask-jwt-extended>=4.6.0
werkzeug>=3.0.0
psycopg2-binary>=2.9.9
python-dotenv>=1.0.0
gunicorn>=21.2.0
```

---

## 🚀 Como Instalar e Executar

### Pré-requisitos
- Python 3.10+
- Node.js 18+
- PostgreSQL 15+ (opcional, SQLite é padrão)

### 1. Clone o projeto
```bash
git clone https://github.com/if/cifrasif.git
cd cifrasif
```

### 2. Backend (Python/Flask)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

pip install -r requirements.txt

# Configurar variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# Iniciar servidor
python app.py
```

### 3. Frontend (abrir direto)
```bash
# Abrir index.html no navegador diretamente
# Ou servir com:
python -m http.server 3000
# Acesse http://localhost:3000
```

### 4. Com PostgreSQL
```bash
# Criar banco
createdb cifrasif

# .env
DATABASE_URL=postgresql://user:password@localhost/cifrasif
JWT_SECRET=sua-chave-secreta-aqui
```

---

## 📁 Estrutura do Projeto

```
cifrasif/
├── index.html              # Frontend completo (React)
├── backend/
│   ├── app.py              # API Flask principal
│   ├── requirements.txt    # Dependências Python
│   └── .env.example        # Variáveis de ambiente
├── README.md               # Esta documentação
└── manifest.json           # PWA manifest
```

---

## 🔌 API Endpoints

### Autenticação
| Método | Rota | Descrição |
|--------|------|-----------|
| POST | /api/auth/register | Cadastro |
| POST | /api/auth/login | Login |
| GET | /api/auth/me | Perfil autenticado |

### Cifras
| Método | Rota | Descrição |
|--------|------|-----------|
| GET | /api/songs | Listar cifras |
| GET | /api/songs/:id | Detalhe da cifra |
| POST | /api/songs | Criar cifra |
| PUT | /api/songs/:id | Editar cifra |
| DELETE | /api/songs/:id | Remover cifra |
| GET | /api/songs/search?q= | Busca inteligente |

### Acordes
| Método | Rota | Descrição |
|--------|------|-----------|
| GET | /api/chords | Biblioteca de acordes |
| POST | /api/chords | Adicionar acorde (admin) |

### Social
| Método | Rota | Descrição |
|--------|------|-----------|
| GET | /api/favorites | Meus favoritos |
| POST | /api/favorites/:id | Toggle favorito |
| POST | /api/songs/:id/rate | Avaliar música |
| GET | /api/playlists | Minhas playlists |
| POST | /api/playlists | Criar playlist |

### Admin
| Método | Rota | Descrição |
|--------|------|-----------|
| GET | /api/admin/stats | Estatísticas |
| GET | /api/admin/users | Listar usuários |

---

## 🎨 Features Implementadas

- ✅ Design iOS Premium com glassmorphism
- ✅ Modo claro/escuro com transição animada
- ✅ Sistema completo de cifras com acordes inline
- ✅ Biblioteca de acordes com diagramas SVG
- ✅ Auto-scroll com controle de velocidade
- ✅ Player YouTube embarcado
- ✅ Busca inteligente com autocomplete
- ✅ Sistema de favoritos
- ✅ Sistema de avaliações com estrelas
- ✅ Playlists personalizadas
- ✅ Login/cadastro de usuários
- ✅ Painel administrativo
- ✅ Responsivo (mobile/tablet/desktop)
- ✅ Animações fluidas (fade, slide, scale, float)
- ✅ Filtros por gênero, dificuldade, artista
- ✅ Logo capivara tecnológica com violão
- ✅ Página de créditos (xshiaxz)
- ✅ PWA manifest
- ✅ API RESTful completa em Flask
- ✅ Autenticação JWT segura
- ✅ Banco SQLite/PostgreSQL

---

## 👨‍💻 Créditos

Desenvolvido com ❤️ por **xshiaxz**  
Para o Instituto Federal — CifrasIF © 2025
