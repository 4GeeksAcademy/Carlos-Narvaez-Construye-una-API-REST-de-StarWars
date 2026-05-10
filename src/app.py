import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Planets, People, Favorites

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace("postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)

@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

@app.route('/')
def sitemap():
    return generate_sitemap(app)

# /////////////////////////////////////////////////////////////////////// trae todos los registros de usuarios
@app.route('/user', methods=['GET'])
def handle_hello():
    try:
        # consultar a la base de datos los registros de usuarios
        query_results = User.query.all()
        if not query_results:
            return jsonify({"msg": "Usuarios no encontrados"}), 400 
        results = list(map(lambda item: item.serialize(), query_results))
        response_body = {"msg": "lista de usuarios encontrada", "results": results}
        return jsonify(response_body), 200
    except Exception as error:
        print(f"Error al obtener los ususarios: {error}")
        return jsonify({"msg": "Internal Server Error", "error": str(error)}), 500

# /////////////////////////////////////////////////////////////////////// Muestra la información de un solo planeta según su id
@app.route('/planet/<int:planet_id>', methods=['GET'])
def planet_by_id(planet_id):
    try:
        # consultar en la tabla planets el primer registro que coincid con el id 
        query_results = Planets.query.filter_by(id=planet_id).first()
        if not query_results:
            return jsonify({"msg": "Planeta no encontrado "}), 400 
        response_body = {"msg": "planeta encontrado", "results": query_results.serialize()}
        return jsonify(response_body), 200
    except Exception as error:
        print(f"Error al obtener el planeta por id: {error}")
        return jsonify({"msg": "Internal Server Error", "error": str(error)}), 500

# /////////////////////////////////////////////////////////////////////// Endpoints de People (NUEVOS)
@app.route('/people', methods=['GET'])
def get_all_people():
    people = People.query.all()
    return jsonify([p.serialize() for p in people]), 200

@app.route('/people/<int:people_id>', methods=['GET'])
def get_one_person(people_id):
    person = People.query.get(people_id)
    if not person: return jsonify({"msg": "Personaje no encontrado"}), 404
    return jsonify(person.serialize()), 200

# /////////////////////////////////////////////////////////////////////// Listar favoritos del usuario actual
@app.route('/users/favorites', methods=['GET'])
def get_user_favorites():
    user_id = 1 # Usuario hardcodeado según instrucciones
    favs = Favorites.query.filter_by(id_user=user_id).all()
    return jsonify([f.serialize() for f in favs]), 200

# /////////////////////////////////////////////////////////////////////// crea la información de un usuario nuevo
@app.route('/user', methods=['POST'])
def create_user():
    data = request.get_json()
    if not data: return jsonify({"msg": "no se proporcionaron datos"}), 400
    email = data.get("email"); password = data.get("password"); is_active = data.get("is_active", False)
    existing_user = User.query.filter_by(email=email).first()
    if existing_user: return jsonify({"msg": "ya existe un usuario registrado con ese email"}), 409
    
    new_user = User(email=email, password=password, is_active=is_active)
    db.session.add(new_user)
    try:
        db.session.commit()
        return jsonify(new_user.serialize()), 201
    except Exception as error:
        return jsonify({"msg": "Internal Server Error", "error": str(error)}), 500

# ///////////////////////////////////////////////////////////////////////////// agregar un planeta como favorito
@app.route('/users/<int:user_id>/favorite/planet/<int:planet_id>', methods=['POST'])
def create_planet_fav(user_id, planet_id):
    user = User.query.get(user_id)
    planet = Planets.query.get(planet_id)
    if not user or not planet: return jsonify({"msg": "Recurso no encontrado"}), 404

    exists = Favorites.query.filter_by(id_user=user_id, id_planet=planet_id).first()
    if exists: return jsonify({"msg": "El planeta ya esta en favoritos"}), 400

    fav = Favorites(id_user=user_id, id_planet=planet_id)
    db.session.add(fav); db.session.commit()
    return jsonify({"msg": "El planeta se agrego a favoritos"}), 201

# ///////////////////////////////////////////////////////////////////////////// eliminar favoritos (DELETE)
@app.route('/favorite/planet/<int:planet_id>', methods=['DELETE'])
def delete_planet_fav(planet_id):
    user_id = 1
    fav = Favorites.query.filter_by(id_user=user_id, id_planet=planet_id).first()
    if not fav: return jsonify({"msg": "Favorito no encontrado"}), 404
    db.session.delete(fav); db.session.commit()
    return jsonify({"msg": "Favorito eliminado"}), 200

if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
