"""
CifrasIF — Backend API
Flask + SQLAlchemy + JWT Authentication
Instituto Federal — Sistema de Cifras para Violão
Desenvolvido por: xshiaxz
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
import os

# ─── CONFIGURAÇÃO ─────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder='../frontend/build', static_url_path='')

app.config.update(
    SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///cifrasif.db'),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    JWT_SECRET_KEY=os.environ.get('JWT_SECRET', 'cifrasif-secret-key-2025'),
    JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=24),
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16MB max upload
)

db = SQLAlchemy(app)
jwt = JWTManager(app)
CORS(app, resources={r"/api/*": {"origins": "*"}})


# ─── MODELS ───────────────────────────────────────────────────────────────────
class User(db.Model):
    """Modelo de usuário do sistema."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='user')  # user, admin, professor
    avatar = db.Column(db.String(10), default='U')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    songs = db.relationship('Song', backref='author', lazy=True)
    favorites = db.relationship('Favorite', backref='user', lazy=True)
    playlists = db.relationship('Playlist', backref='owner', lazy=True)
    ratings = db.relationship('Rating', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'avatar': self.avatar,
            'created_at': self.created_at.isoformat(),
            'is_active': self.is_active,
        }


class Song(db.Model):
    """Modelo de cifra/música."""
    __tablename__ = 'songs'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(150), nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    difficulty = db.Column(db.Integer, default=2)  # 1-5
    lyrics = db.Column(db.Text, nullable=False)
    chords = db.Column(db.String(500))  # JSON string
    youtube_id = db.Column(db.String(20))
    emoji = db.Column(db.String(10), default='🎵')
    views = db.Column(db.Integer, default=0)
    is_published = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    favorites = db.relationship('Favorite', backref='song', lazy=True)
    ratings = db.relationship('Rating', backref='song', lazy=True)

    def avg_rating(self):
        if not self.ratings:
            return 0
        return round(sum(r.value for r in self.ratings) / len(self.ratings), 1)

    def to_dict(self):
        import json
        return {
            'id': self.id,
            'title': self.title,
            'artist': self.artist,
            'genre': self.genre,
            'difficulty': self.difficulty,
            'lyrics': self.lyrics,
            'chords': json.loads(self.chords) if self.chords else [],
            'youtube_id': self.youtube_id,
            'emoji': self.emoji,
            'views': self.views,
            'is_published': self.is_published,
            'rating': self.avg_rating(),
            'rating_count': len(self.ratings),
            'created_at': self.created_at.isoformat(),
        }


class Chord(db.Model):
    """Modelo de acorde/diagrama."""
    __tablename__ = 'chords'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False)
    chord_type = db.Column(db.String(30), nullable=False)
    fingers = db.Column(db.Text, nullable=False)  # JSON
    fret = db.Column(db.Integer, default=0)
    description = db.Column(db.String(500))

    def to_dict(self):
        import json
        return {
            'id': self.id,
            'name': self.name,
            'type': self.chord_type,
            'fingers': json.loads(self.fingers),
            'fret': self.fret,
            'description': self.description,
        }


class Playlist(db.Model):
    """Modelo de playlist personalizada."""
    __tablename__ = 'playlists'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    emoji = db.Column(db.String(10), default='🎵')
    description = db.Column(db.String(500))
    is_public = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    items = db.relationship('PlaylistItem', backref='playlist', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'emoji': self.emoji,
            'description': self.description,
            'is_public': self.is_public,
            'count': len(self.items),
            'created_at': self.created_at.isoformat(),
        }


class PlaylistItem(db.Model):
    """Itens de uma playlist."""
    __tablename__ = 'playlist_items'

    id = db.Column(db.Integer, primary_key=True)
    playlist_id = db.Column(db.Integer, db.ForeignKey('playlists.id'))
    song_id = db.Column(db.Integer, db.ForeignKey('songs.id'))
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    order = db.Column(db.Integer, default=0)


class Favorite(db.Model):
    """Músicas favoritas do usuário."""
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    song_id = db.Column(db.Integer, db.ForeignKey('songs.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Rating(db.Model):
    """Avaliações de músicas."""
    __tablename__ = 'ratings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    song_id = db.Column(db.Integer, db.ForeignKey('songs.id'))
    value = db.Column(db.Float, nullable=False)  # 1.0 - 5.0
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ─── HELPERS ──────────────────────────────────────────────────────────────────
def admin_required(fn):
    """Decorator para rotas exclusivas de administrador."""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user or user.role not in ('admin', 'professor'):
            return jsonify({'error': 'Acesso negado'}), 403
        return fn(*args, **kwargs)
    return wrapper


def paginate_query(query, page=1, per_page=20):
    """Paginação genérica."""
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        'items': paginated.items,
        'total': paginated.total,
        'pages': paginated.pages,
        'page': page,
        'per_page': per_page,
        'has_next': paginated.has_next,
        'has_prev': paginated.has_prev,
    }


# ─── AUTH ROUTES ──────────────────────────────────────────────────────────────
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Cadastro de novo usuário."""
    data = request.get_json()
    required = ['name', 'email', 'password']

    if not all(field in data for field in required):
        return jsonify({'error': 'Campos obrigatórios: nome, email, senha'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email já cadastrado'}), 409

    if len(data['password']) < 6:
        return jsonify({'error': 'Senha deve ter ao menos 6 caracteres'}), 400

    user = User(
        name=data['name'],
        email=data['email'],
        avatar=data['name'][0].upper(),
        role=data.get('role', 'user'),
    )
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=user.id)
    return jsonify({
        'message': 'Conta criada com sucesso!',
        'token': token,
        'user': user.to_dict(),
    }), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login de usuário."""
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email e senha são obrigatórios'}), 400

    user = User.query.filter_by(email=data['email']).first()

    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Credenciais inválidas'}), 401

    if not user.is_active:
        return jsonify({'error': 'Conta desativada. Entre em contato com o suporte'}), 403

    token = create_access_token(identity=user.id)
    return jsonify({
        'message': 'Login realizado com sucesso!',
        'token': token,
        'user': user.to_dict(),
    })


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_me():
    """Retorna dados do usuário autenticado."""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict())


# ─── SONGS ROUTES ─────────────────────────────────────────────────────────────
@app.route('/api/songs', methods=['GET'])
def get_songs():
    """Lista músicas com filtros e paginação."""
    query = Song.query.filter_by(is_published=True)

    # Filtros
    if genre := request.args.get('genre'):
        query = query.filter(Song.genre.ilike(f'%{genre}%'))

    if diff := request.args.get('difficulty'):
        query = query.filter_by(difficulty=int(diff))

    if artist := request.args.get('artist'):
        query = query.filter(Song.artist.ilike(f'%{artist}%'))

    if search := request.args.get('q'):
        query = query.filter(
            db.or_(
                Song.title.ilike(f'%{search}%'),
                Song.artist.ilike(f'%{search}%'),
                Song.genre.ilike(f'%{search}%'),
            )
        )

    # Ordenação
    sort = request.args.get('sort', 'views')
    if sort == 'title':
        query = query.order_by(Song.title)
    elif sort == 'newest':
        query = query.order_by(Song.created_at.desc())
    else:
        query = query.order_by(Song.views.desc())

    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    result = paginate_query(query, page, per_page)

    return jsonify({
        **result,
        'items': [s.to_dict() for s in result['items']],
    })


@app.route('/api/songs/<int:song_id>', methods=['GET'])
def get_song(song_id):
    """Retorna detalhes de uma música e incrementa visualizações."""
    song = Song.query.get_or_404(song_id)
    song.views += 1
    db.session.commit()
    return jsonify(song.to_dict())


@app.route('/api/songs', methods=['POST'])
@jwt_required()
def create_song():
    """Cria nova cifra (usuário autenticado)."""
    user_id = get_jwt_identity()
    data = request.get_json()
    import json

    required = ['title', 'artist', 'genre', 'lyrics']
    if not all(f in data for f in required):
        return jsonify({'error': 'Campos obrigatórios ausentes'}), 400

    song = Song(
        title=data['title'],
        artist=data['artist'],
        genre=data['genre'],
        lyrics=data['lyrics'],
        difficulty=data.get('difficulty', 2),
        chords=json.dumps(data.get('chords', [])),
        youtube_id=data.get('youtube_id', ''),
        emoji=data.get('emoji', '🎵'),
        author_id=user_id,
        is_published=data.get('is_published', True),
    )
    db.session.add(song)
    db.session.commit()
    return jsonify(song.to_dict()), 201


@app.route('/api/songs/<int:song_id>', methods=['PUT'])
@jwt_required()
def update_song(song_id):
    """Atualiza uma cifra."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    song = Song.query.get_or_404(song_id)

    if song.author_id != user_id and user.role not in ('admin',):
        return jsonify({'error': 'Sem permissão para editar esta cifra'}), 403

    data = request.get_json()
    import json

    for field in ['title', 'artist', 'genre', 'lyrics', 'difficulty', 'youtube_id', 'emoji']:
        if field in data:
            setattr(song, field, data[field])
    if 'chords' in data:
        song.chords = json.dumps(data['chords'])
    if 'is_published' in data:
        song.is_published = data['is_published']

    song.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(song.to_dict())


@app.route('/api/songs/<int:song_id>', methods=['DELETE'])
@admin_required
def delete_song(song_id):
    """Remove uma cifra (admin)."""
    song = Song.query.get_or_404(song_id)
    db.session.delete(song)
    db.session.commit()
    return jsonify({'message': 'Cifra removida com sucesso'})


@app.route('/api/songs/search', methods=['GET'])
def search_songs():
    """Busca inteligente com autocomplete."""
    q = request.args.get('q', '')
    if len(q) < 2:
        return jsonify([])

    songs = Song.query.filter(
        db.or_(
            Song.title.ilike(f'%{q}%'),
            Song.artist.ilike(f'%{q}%'),
        ),
        Song.is_published == True
    ).limit(8).all()

    return jsonify([{
        'id': s.id,
        'title': s.title,
        'artist': s.artist,
        'genre': s.genre,
        'emoji': s.emoji,
    } for s in songs])


# ─── CHORDS ROUTES ────────────────────────────────────────────────────────────
@app.route('/api/chords', methods=['GET'])
def get_chords():
    """Lista biblioteca de acordes."""
    chord_type = request.args.get('type')
    query = Chord.query
    if chord_type:
        query = query.filter_by(chord_type=chord_type)
    chords = query.all()
    return jsonify([c.to_dict() for c in chords])


@app.route('/api/chords/<int:chord_id>', methods=['GET'])
def get_chord(chord_id):
    """Detalhes de um acorde."""
    chord = Chord.query.get_or_404(chord_id)
    return jsonify(chord.to_dict())


@app.route('/api/chords', methods=['POST'])
@admin_required
def create_chord():
    """Adiciona acorde à biblioteca (admin)."""
    data = request.get_json()
    import json

    chord = Chord(
        name=data['name'],
        chord_type=data['type'],
        fingers=json.dumps(data['fingers']),
        fret=data.get('fret', 0),
        description=data.get('description', ''),
    )
    db.session.add(chord)
    db.session.commit()
    return jsonify(chord.to_dict()), 201


# ─── FAVORITES ROUTES ─────────────────────────────────────────────────────────
@app.route('/api/favorites', methods=['GET'])
@jwt_required()
def get_favorites():
    """Lista favoritos do usuário."""
    user_id = get_jwt_identity()
    favs = Favorite.query.filter_by(user_id=user_id).all()
    songs = [Song.query.get(f.song_id).to_dict() for f in favs if Song.query.get(f.song_id)]
    return jsonify(songs)


@app.route('/api/favorites/<int:song_id>', methods=['POST'])
@jwt_required()
def toggle_favorite(song_id):
    """Adiciona ou remove dos favoritos."""
    user_id = get_jwt_identity()
    Song.query.get_or_404(song_id)

    existing = Favorite.query.filter_by(user_id=user_id, song_id=song_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'message': 'Removido dos favoritos', 'is_favorite': False})
    else:
        fav = Favorite(user_id=user_id, song_id=song_id)
        db.session.add(fav)
        db.session.commit()
        return jsonify({'message': 'Adicionado aos favoritos!', 'is_favorite': True})


# ─── RATINGS ROUTES ───────────────────────────────────────────────────────────
@app.route('/api/songs/<int:song_id>/rate', methods=['POST'])
@jwt_required()
def rate_song(song_id):
    """Avalia uma música."""
    user_id = get_jwt_identity()
    Song.query.get_or_404(song_id)
    data = request.get_json()
    value = float(data.get('rating', 0))

    if not 1.0 <= value <= 5.0:
        return jsonify({'error': 'Avaliação deve ser entre 1 e 5'}), 400

    rating = Rating.query.filter_by(user_id=user_id, song_id=song_id).first()
    if rating:
        rating.value = value
    else:
        rating = Rating(user_id=user_id, song_id=song_id, value=value)
        db.session.add(rating)

    db.session.commit()
    return jsonify({'message': 'Avaliação salva!', 'rating': value})


# ─── PLAYLISTS ROUTES ─────────────────────────────────────────────────────────
@app.route('/api/playlists', methods=['GET'])
@jwt_required()
def get_playlists():
    """Playlists do usuário."""
    user_id = get_jwt_identity()
    playlists = Playlist.query.filter_by(owner_id=user_id).all()
    return jsonify([p.to_dict() for p in playlists])


@app.route('/api/playlists', methods=['POST'])
@jwt_required()
def create_playlist():
    """Cria nova playlist."""
    user_id = get_jwt_identity()
    data = request.get_json()

    playlist = Playlist(
        name=data['name'],
        emoji=data.get('emoji', '🎵'),
        description=data.get('description', ''),
        is_public=data.get('is_public', False),
        owner_id=user_id,
    )
    db.session.add(playlist)
    db.session.commit()
    return jsonify(playlist.to_dict()), 201


@app.route('/api/playlists/<int:playlist_id>/songs', methods=['POST'])
@jwt_required()
def add_to_playlist(playlist_id):
    """Adiciona música à playlist."""
    user_id = get_jwt_identity()
    playlist = Playlist.query.get_or_404(playlist_id)

    if playlist.owner_id != user_id:
        return jsonify({'error': 'Sem permissão'}), 403

    data = request.get_json()
    song_id = data.get('song_id')
    Song.query.get_or_404(song_id)

    item = PlaylistItem(
        playlist_id=playlist_id,
        song_id=song_id,
        order=len(playlist.items),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({'message': 'Música adicionada à playlist!'})


# ─── ADMIN ROUTES ─────────────────────────────────────────────────────────────
@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def admin_stats():
    """Estatísticas gerais do sistema."""
    return jsonify({
        'songs': Song.query.count(),
        'users': User.query.count(),
        'chords': Chord.query.count(),
        'total_views': db.session.query(db.func.sum(Song.views)).scalar() or 0,
        'favorites': Favorite.query.count(),
        'playlists': Playlist.query.count(),
        'ratings': Rating.query.count(),
    })


@app.route('/api/admin/users', methods=['GET'])
@admin_required
def admin_users():
    """Lista todos os usuários (admin)."""
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify([u.to_dict() for u in users])


@app.route('/api/admin/users/<int:user_id>/toggle', methods=['POST'])
@admin_required
def toggle_user(user_id):
    """Ativa/desativa usuário."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({'message': f'Usuário {"ativado" if user.is_active else "desativado"}', 'is_active': user.is_active})


# ─── SERVE FRONTEND ───────────────────────────────────────────────────────────
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    """Serve o frontend React."""
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')


# ─── HEALTH CHECK ─────────────────────────────────────────────────────────────
@app.route('/api/health')
def health():
    return jsonify({
        'status': 'online',
        'service': 'CifrasIF API',
        'version': '1.0.0',
        'timestamp': datetime.utcnow().isoformat(),
    })


# ─── SEED DATA ────────────────────────────────────────────────────────────────
def seed_database():
    """Popula o banco com dados iniciais."""
    import json

    if User.query.count() > 0:
        return

    # Admin
    admin = User(name='Administrador IF', email='admin@if.edu.br', role='admin', avatar='A')
    admin.set_password('admin123')
    db.session.add(admin)

    # Acordes
    chords_data = [
        ('Dó', 'Maior', [[1,2,'B'],[2,3,'G'],[3,2,'A'],[4,1,'E'],[5,0,'d'],[6,0,'g']], 0),
        ('Ré', 'Maior', [[1,3,'B'],[2,2,'E'],[3,2,'B'],[4,0,None],[5,'x',None],[6,'x',None]], 0),
        ('Mi', 'Maior', [[1,0,None],[2,0,None],[3,1,'G'],[4,2,'A'],[5,2,'D'],[6,0,None]], 0),
        ('Sol', 'Maior', [[1,3,'e'],[2,0,None],[3,0,None],[4,0,None],[5,2,'A'],[6,3,'E']], 0),
        ('Am', 'Menor', [[1,0,None],[2,1,'B'],[3,2,'G'],[4,2,'D'],[5,0,None],[6,'x',None]], 0),
        ('Em', 'Menor', [[1,0,None],[2,0,None],[3,0,None],[4,2,'A'],[5,2,'D'],[6,0,None]], 0),
        ('G7', '7ª Dom.', [[1,1,'e'],[2,0,None],[3,0,None],[4,0,None],[5,2,'A'],[6,3,'E']], 0),
        ('Bdim', 'Diminuto', [[1,'x',None],[2,3,'e'],[3,2,'B'],[4,3,'G'],[5,1,'D'],[6,'x',None]], 0),
    ]

    for name, chord_type, fingers, fret in chords_data:
        chord = Chord(name=name, chord_type=chord_type, fingers=json.dumps(fingers), fret=fret)
        db.session.add(chord)

    # Músicas
    songs_data = [
        ('Garota de Ipanema', 'Tom Jobim', 'Bossa Nova', 2, 'vPBsxCcRw_E', '🎵', '[Fá]Olha que [Sol7]coisa mais linda...', ['Fá','Sol7','Mi7','Lam7']),
        ('No Woman No Cry', 'Bob Marley', 'Reggae', 1, 'x59kS2AOrGM', '🇯🇲', '[Dó]No woman [Sol]no cry...', ['Dó','Sol','Lam','Fá']),
        ('Wonderwall', 'Oasis', 'Rock', 2, 'bx1Bh8ZvH84', '🎸', '[Em7]Today is gonna be...', ['Em7','G','Dsus4','A7sus4']),
    ]

    db.session.flush()
    for title, artist, genre, diff, yt, emoji, lyrics, chords in songs_data:
        song = Song(
            title=title, artist=artist, genre=genre, difficulty=diff,
            youtube_id=yt, emoji=emoji, lyrics=lyrics,
            chords=json.dumps(chords), author_id=admin.id,
        )
        db.session.add(song)

    db.session.commit()
    print("✅ Banco de dados populado com sucesso!")


# ─── ENTRY POINT ──────────────────────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_database()

    print("""
╔═══════════════════════════════════════╗
║     🎸 CifrasIF API — Iniciando       ║
║     Instituto Federal                 ║
║     Desenvolvido por: xshiaxz         ║
╚═══════════════════════════════════════╝

🌐 API: http://localhost:5000/api
📚 Docs: http://localhost:5000/api/health
    """)
    app.run(debug=True, host='0.0.0.0', port=5000)
