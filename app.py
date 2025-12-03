from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
from sqlalchemy import func
import random
import os
import time

app = Flask(__name__)

CORS(app, resources={r"/*": {"origins": "*"}})

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:Usuario01@localhost/jobleon_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

db = SQLAlchemy(app)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('admin', 'client', 'professional'), default='client')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    verification_token = db.Column(db.String(100), nullable=True)
    professional_profile = db.relationship('ProfessionalProfile', backref='user', uselist=False)

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)
    icon_name = db.Column(db.String(50))

class ProfessionalProfile(db.Model):
    __tablename__ = 'professional_profiles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    phone = db.Column(db.String(20))
    description = db.Column(db.Text)
    photo_url = db.Column(db.String(255))
    is_phone_verified = db.Column(db.Boolean, default=False)
    reviews = db.relationship('Review', backref='professional', lazy=True)

class PortfolioImage(db.Model):
    __tablename__ = 'portfolio_images'
    id = db.Column(db.Integer, primary_key=True)
    professional_id = db.Column(db.Integer, db.ForeignKey('professional_profiles.id'), nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Review(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('professional_profiles.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    is_visible = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    client = db.relationship('User', foreign_keys=[client_id])

class Faq(db.Model):
    __tablename__ = 'faqs'
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(255), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    display_order = db.Column(db.Integer, default=0)

@app.route('/')
def home():
    return jsonify({"message": "API de JobLeon funcionando correctamente 🦁"})

@app.route('/uploads/<name>')
def download_file(name):
    return send_from_directory(app.config['UPLOAD_FOLDER'], name)

@app.route('/api/register', methods=['POST'])
def register_user():
    data = request.get_json() 
    
    if not data or not data.get('email') or not data.get('password') or not data.get('name'):
        return jsonify({"error": "Faltan datos obligatorios"}), 400
    
    existing_user = User.query.filter_by(email=data['email']).first()
    if existing_user:
        return jsonify({"error": "El correo electrónico ya está registrado"}), 409
    
    hashed_password = generate_password_hash(data['password'])
    verification_code = str(random.randint(100000, 999999))
    
    new_user = User(
        name=data['name'],
        email=data['email'],
        password_hash=hashed_password,
        role=data.get('role', 'client'),
        verification_token=verification_code
    )
    
    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "Usuario registrado."}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Error interno: {str(e)}"}), 500

@app.route('/api/verify-code', methods=['POST'])
def verify_code():
    data = request.get_json()
    email = data.get('email')
    code = data.get('code')
    
    if not email or not code:
        return jsonify({"error": "Faltan datos"}), 400
    
    user = User.query.filter_by(email=email, verification_token=code).first()
    
    if not user:
        return jsonify({"error": "Código incorrecto o correo inválido"}), 400
        
    try:
        user.verification_token = None
        profile = ProfessionalProfile.query.filter_by(user_id=user.id).first()
        if profile:
            profile.is_phone_verified = True
        db.session.commit()
        return jsonify({"message": "¡Cuenta verificada exitosamente!"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login_user():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Faltan credenciales"}), 400
        
    user = User.query.filter_by(email=data['email']).first()
    
    if user and check_password_hash(user.password_hash, data['password']):
        if not user.is_active:
             return jsonify({"error": "Cuenta bloqueada. Contacte al administrador."}), 403
        return jsonify({
            "message": "Login exitoso",
            "user": {
                "id": user.id, "name": user.name, "email": user.email, "role": user.role
            }
        }), 200
    
    return jsonify({"error": "Credenciales inválidas"}), 401

@app.route('/api/request-password-reset', methods=['POST'])
def request_password_reset():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({"error": "Faltan datos"}), 400

    user = User.query.filter_by(email=email).first()

    if user:
        print(f"--> [SIMULACIÓN] Enviando token de reset al correo: {email}")
    else:
        print(f"--> [SIMULACIÓN] Intento de reset para correo no existente: {email}")

    return jsonify({"message": "Si el correo está registrado, recibirás instrucciones pronto."}), 200

@app.route('/api/profile/<int:user_id>', methods=['GET'])
def get_profile(user_id):
    profile = ProfessionalProfile.query.filter_by(user_id=user_id).first()
    if not profile:
        return jsonify({"message": "Perfil no encontrado", "exists": False}), 200
    
    portfolio_images = PortfolioImage.query.filter_by(professional_id=profile.id).all()
    portfolio_list = [{'id': img.id, 'image_url': img.image_url} for img in portfolio_images]

    return jsonify({
        "exists": True,
        "phone": profile.phone,
        "description": profile.description,
        "category_id": profile.category_id,
        "photo_url": profile.photo_url if profile.photo_url else "",
        "portfolio": portfolio_list
    }), 200

@app.route('/api/profile/<int:user_id>', methods=['POST'])
def save_profile(user_id):
    phone = request.form.get('phone')
    description = request.form.get('description')
    category_id = request.form.get('category_id')

    if not phone or not description or not category_id:
        return jsonify({"error": "Faltan datos obligatorios"}), 400

    profile = ProfessionalProfile.query.filter_by(user_id=user_id).first()
    
    filename = None
    if 'photo' in request.files:
        file = request.files['photo']
        if file and file.filename != '' and allowed_file(file.filename):
            original_filename = secure_filename(file.filename)
            timestamp = int(datetime.utcnow().timestamp())
            filename = f"u{user_id}_{timestamp}_{original_filename}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    try:
        if profile:
            profile.phone = phone
            profile.description = description
            profile.category_id = category_id
            if filename:
                profile.photo_url = filename 
            message = "Perfil actualizado correctamente"
        else:
            profile = ProfessionalProfile(
                user_id=user_id,
                category_id=category_id,
                phone=phone,
                description=description,
                photo_url=filename if filename else ''
            )
            db.session.add(profile)
            db.session.flush() 
            message = "Perfil creado exitosamente"
        
        if 'portfolio_photos' in request.files:
            files = request.files.getlist('portfolio_photos')
            for file in files:
                if file and file.filename != '' and allowed_file(file.filename):
                    original_name = secure_filename(file.filename)
                    unique_name = f"p{profile.id}_{int(time.time())}_{original_name}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
                    new_img = PortfolioImage(professional_id=profile.id, image_url=unique_name)
                    db.session.add(new_img)

        db.session.commit()
        
        updated_portfolio = PortfolioImage.query.filter_by(professional_id=profile.id).all()
        portfolio_list = [{'id': img.id, 'image_url': img.image_url} for img in updated_portfolio]

        return jsonify({
            "message": message, 
            "photo_url": profile.photo_url,
            "portfolio": portfolio_list
        }), 200

    except Exception as e:
        db.session.rollback()
        print("Error saving profile:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/portfolio/<int:image_id>', methods=['DELETE'])
def delete_portfolio_image(image_id):
    try:
        image = PortfolioImage.query.get(image_id)
        if not image:
            return jsonify({"error": "Imagen no encontrada"}), 404
        
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], image.image_url)
        if os.path.exists(file_path):
            os.remove(file_path)
            
        db.session.delete(image)
        db.session.commit()
        return jsonify({"message": "Imagen eliminada"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/categories', methods=['GET'])
def get_categories():
    try:
        categories = Category.query.all()
        return jsonify([{"id": c.id, "name": c.name, "icon": c.icon_name} for c in categories]), 200
    except Exception:
        return jsonify([]), 200

@app.route('/api/search', methods=['GET'])
def search_professionals():
    category_id = request.args.get('category')
    min_rating = request.args.get('min_rating', type=float, default=0)
    
    query = db.session.query(
        ProfessionalProfile,
        User.name,
        Category.name.label('category_name'),
        func.coalesce(
            db.session.query(func.avg(Review.rating))
            .filter(Review.professional_id == ProfessionalProfile.id)
            .filter(Review.is_visible == True)
            .scalar_subquery(), 0
        ).label('avg_rating')
    ).join(User, ProfessionalProfile.user_id == User.id)\
     .join(Category, ProfessionalProfile.category_id == Category.id)
    
    if category_id and category_id != 'null' and category_id != '':
        try:
            cat_id_int = int(category_id)
            if cat_id_int > 0:
                query = query.filter(ProfessionalProfile.category_id == cat_id_int)
        except ValueError:
            pass
    
    results = query.all()
    response_data = []
    base_url = request.host_url + 'uploads/'

    for profile, user_name, cat_name, avg_rating in results:
        rating = float(avg_rating) if avg_rating else 0.0
        full_photo_url = base_url + profile.photo_url if profile.photo_url else "https://via.placeholder.com/150"

        if rating >= min_rating:
            response_data.append({
                "id": profile.id, "user_id": profile.user_id, "name": user_name,
                "category": cat_name, "photo_url": full_photo_url,
                "description": profile.description, "rating": round(rating, 1),
                "is_verified": profile.is_phone_verified
            })
            
    response_data.sort(key=lambda x: x['rating'], reverse=True)
    return jsonify(response_data), 200

@app.route('/api/public-profile/<int:profile_id>', methods=['GET'])
def get_public_profile(profile_id):
    result = db.session.query(ProfessionalProfile, User.name, Category.name.label('category_name'))\
        .join(User, ProfessionalProfile.user_id == User.id)\
        .join(Category, ProfessionalProfile.category_id == Category.id)\
        .filter(ProfessionalProfile.id == profile_id).first()
        
    if not result:
        return jsonify({"error": "Perfil no encontrado"}), 404
        
    profile, user_name, cat_name = result
    base_url = request.host_url + 'uploads/'
    full_photo_url = base_url + profile.photo_url if profile.photo_url else "https://via.placeholder.com/150"

    portfolio_images = PortfolioImage.query.filter_by(professional_id=profile.id).all()
    portfolio_list = [{'id': img.id, 'image_url': img.image_url} for img in portfolio_images]

    return jsonify({
        "id": profile.id, "name": user_name, "category": cat_name,
        "phone": profile.phone, "description": profile.description,
        "photo_url": full_photo_url, "is_verified": profile.is_phone_verified,
        "portfolio": portfolio_list
    })

@app.route('/api/professional/reputation/<int:user_id>', methods=['GET'])
def get_reputation(user_id):
    connection = None
    cursor = None
    try:
        connection = db.engine.raw_connection()
        cursor = connection.cursor(dictionary=True) 
        
        sql_summary = "SELECT * FROM view_professional_ratings WHERE user_id = %s"
        cursor.execute(sql_summary, (user_id,))
        summary = cursor.fetchone()

        if not summary:
            return jsonify({"message": "Perfil profesional no encontrado"}), 404

        prof_id = summary['professional_id']
        sql_reviews = """
            SELECT r.rating, r.comment, r.created_at, u.name as client_name
            FROM reviews r
            JOIN users u ON r.client_id = u.id
            WHERE r.professional_id = %s AND r.is_visible = TRUE
            ORDER BY r.created_at DESC
        """
        cursor.execute(sql_reviews, (prof_id,))
        reviews = cursor.fetchall()
        return jsonify({"stats": summary, "reviews": reviews}), 200

    except Exception as e:
        print(f"Error en reputación: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if connection: connection.close()

@app.route('/api/reviews/<int:profile_id>', methods=['GET'])
def get_profile_reviews(profile_id): 
    reviews = db.session.query(Review, User.name)\
        .join(User, Review.client_id == User.id)\
        .filter(Review.professional_id == profile_id)\
        .filter(Review.is_visible == True)\
        .order_by(Review.created_at.desc())\
        .all()
    data = []
    for review, client_name in reviews:
        data.append({
            "id": review.id, "client_name": client_name,
            "rating": review.rating, "comment": review.comment,
            "date": review.created_at.strftime('%Y-%m-%d')
        })
    return jsonify(data)

@app.route('/api/reviews', methods=['POST'])
def add_review():
    data = request.get_json()
    if not data.get('client_id') or not data.get('professional_id') or not data.get('rating'):
        return jsonify({"error": "Faltan datos"}), 400
    new_review = Review(
        client_id=data['client_id'], professional_id=data['professional_id'],
        rating=data['rating'], comment=data.get('comment', '')
    )
    try:
        db.session.add(new_review)
        db.session.commit()
        return jsonify({"message": "Reseña publicada exitosamente"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/faqs', methods=['GET'])
def get_public_faqs():
    try:
        faqs = Faq.query.order_by(Faq.display_order).all()
        return jsonify([{'id': f.id, 'question': f.question, 'answer': f.answer} for f in faqs]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/users', methods=['GET'])
def get_users():
    users = User.query.all()
    users_list = []
    for u in users:
        users_list.append({
            'id': u.id, 'name': u.name, 'email': u.email,
            'role': u.role, 'is_active': u.is_active
        })
    return jsonify(users_list)

@app.route('/api/admin/users/<int:user_id>/status', methods=['PUT'])
def update_user_status(user_id):
    data = request.get_json()
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'Usuario no encontrado'}), 404
    user.is_active = data.get('is_active')
    db.session.commit()
    return jsonify({'message': 'Estado actualizado'})

@app.route('/api/admin/reviews', methods=['GET'])
def get_all_reviews():
    all_reviews = Review.query.all()
    reviews_list = []
    for r in all_reviews:
        client_name = r.client.name if r.client else "Desconocido"
        prof_name = "Pro"
        if r.professional and r.professional.user:
            prof_name = r.professional.user.name
        
        reviews_list.append({
            'id': r.id, 'client': client_name, 'professional': prof_name,
            'rating': r.rating, 'comment': r.comment, 'is_visible': r.is_visible
        })
    return jsonify(reviews_list)

@app.route('/api/admin/reviews/<int:review_id>/visibility', methods=['PUT'])
def update_review_visibility(review_id):
    data = request.get_json()
    review = Review.query.get(review_id)
    if not review:
        return jsonify({'message': 'Reseña no encontrada'}), 404
    review.is_visible = data.get('is_visible')
    db.session.commit()
    return jsonify({'message': 'Visibilidad actualizada'})

@app.route('/api/admin/faqs', methods=['GET', 'POST'])
def manage_faqs():
    if request.method == 'GET':
        faqs = Faq.query.order_by(Faq.display_order).all()
        return jsonify([{'id': f.id, 'question': f.question, 'answer': f.answer} for f in faqs])
    
    if request.method == 'POST':
        data = request.get_json()
        new_faq = Faq(question=data['question'], answer=data['answer'])
        db.session.add(new_faq)
        db.session.commit()
        return jsonify({
            'message': 'FAQ creada', 
            'faq': {'id': new_faq.id, 'question': new_faq.question, 'answer': new_faq.answer}
        })

if __name__ == '__main__':
    with app.app_context():
        pass
    app.run(host='0.0.0.0', debug=True, port=5000)