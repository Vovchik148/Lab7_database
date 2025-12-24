from flask import Flask, render_template, jsonify, request
from pymongo import MongoClient
from bson import json_util, ObjectId
import json
from datetime import datetime
import uuid
import re

app = Flask(__name__)

client = MongoClient("mongodb://localhost:27018/")
db = client.blog_system
posts_collection = db.posts
users_collection = db.users
categories_collection = db.categories

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/posts', methods=['GET'])
def get_posts():
    search_query = request.args.get('q')
    tag_query = request.args.get('tag')
    
    filter_doc = {}

    if search_query:
        filter_doc["$text"] = {"$search": search_query}
    
    if tag_query:
        filter_doc["tags"] = tag_query

    cursor = posts_collection.find(filter_doc)
    
    if search_query:
        cursor = cursor.sort({"score": {"$meta": "textScore"}})
    else:
        cursor = cursor.sort("created_at", -1)

    posts = list(cursor.limit(20))
    return json.loads(json_util.dumps(posts))

import uuid

@app.route('/api/posts', methods=['POST'])
def create_post():
    data = request.json
    if not data:
        return jsonify({"success": False, "message": "Дані не отримано"}), 400

    author = users_collection.find_one({"role": {"$in": ["admin", "author"]}})
    if not author:
        author = {"_id": ObjectId(), "username": "SystemAdmin"}

    base_slug = data.get('title', '').lower().replace(" ", "-")
    if not re.match(r'^[a-z0-9-]+$', base_slug):
        safe_slug = f"post-{uuid.uuid4().hex[:8]}"
    else:
        safe_slug = base_slug

    raw_tags = data.get('tags')
    tags_list = []

    if isinstance(raw_tags, list):
        tags_list = raw_tags
    elif isinstance(raw_tags, str):
        tags_list = raw_tags.split(',')

    clean_tags = [str(t).strip().replace('#', '') for t in tags_list if str(t).strip()]

    new_post = {
        "title": data.get('title'),
        "slug": safe_slug,
        "content": data.get('content'),
        "excerpt": (data.get('content', '')[:100] + "...") if data.get('content') else "",
        "author": {
            "user_id": author['_id'],
            "username": author['username']
        },
        "category": {"name": "General"}, 
        "tags": clean_tags,
        "status": "published",
        "comments": [],
        "statistics": {"views": 0, "likes": 0, "comments_count": 0},
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    try:
        posts_collection.insert_one(new_post)
        return jsonify({"success": True, "message": "Пост створено!"})
    except Exception as e:
        return jsonify({"success": False, "message": f"Помилка бази даних: {str(e)}"}), 500

@app.route('/api/posts/<id>/like', methods=['POST'])
def like_post(id):
    posts_collection.update_one(
        {"_id": ObjectId(id)},
        {"$inc": {"statistics.likes": 1}}
    )
    return jsonify({"success": True})

@app.route('/api/posts/<id>/dislike', methods=['POST'])
def dislike_post(id):
    # Інкрементуємо (збільшуємо на 1) поле dislikes
    posts_collection.update_one(
        {"_id": ObjectId(id)},
        {"$inc": {"statistics.dislikes": 1}}
    )
    return jsonify({"success": True})

@app.route('/api/posts/<id>/view', methods=['POST'])
def view_post(id):
    posts_collection.update_one(
        {"_id": ObjectId(id)},
        {"$inc": {"statistics.views": 1}}
    )
    return jsonify({"success": True})

@app.route('/api/posts/<id>/comment', methods=['POST'])
def add_comment(id):
    data = request.json
    
    if not data:
        return jsonify({"success": False, "message": "Дані не отримано"}), 400

    text = data.get('text')
    if not text:
        return jsonify({"success": False, "message": "Коментар не може бути порожнім"}), 400
    
    author = users_collection.find_one()

    if not author:
        author = {
            "_id": ObjectId(),
            "username": "Anonymous"
        }

    new_comment = {
        "comment_id": ObjectId(),
        "author": {
            "user_id": author['_id'], 
            "username": author['username']
        },
        "text": text,
        "created_at": datetime.now(),
        "status": "pending",
        "likes": 0
    }

    posts_collection.update_one(
        {"_id": ObjectId(id)},
        {
            "$push": {"comments": new_comment},
            "$inc": {"statistics.comments_count": 1}
        }
    )
    return jsonify({"success": True})

@app.route('/api/posts/<post_id>/comments/<comment_id>/approve', methods=['POST'])
def approve_comment(post_id, comment_id):
    try:
        # Конвертуємо рядки ID у формат MongoDB ObjectId
        p_id = ObjectId(post_id)
        c_id = ObjectId(comment_id)
    except:
        return jsonify({"success": False, "message": "Невірний ID"}), 400

    result = posts_collection.update_one(
        {"_id": p_id, "comments.comment_id": c_id},
        {"$set": {"comments.$.status": "approved"}}
    )

    if result.modified_count > 0:
        return jsonify({"success": True})
    else:
        return jsonify({"success": False, "message": "Коментар не знайдено"}), 404

if __name__ == '__main__':
    app.run(debug=True, port=5000)