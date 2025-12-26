from flask import Flask, render_template, jsonify, request
from pymongo import MongoClient
from bson import json_util, ObjectId
import json
from datetime import datetime
import re
import uuid
from typing import Any, Dict

app = Flask(__name__)

client = MongoClient("mongodb://localhost:27018/")
db = client.blog_system
posts_collection = db.posts
users_collection = db.users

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

@app.route('/api/posts/<id>', methods=['GET'])
def get_single_post(id):
    try:
        post = posts_collection.find_one({"_id": ObjectId(id)})
        if post:
            return json.loads(json_util.dumps(post)), 200
        return jsonify({"success": False, "message": "Пост не знайдено"}), 404
    except:
        return jsonify({"success": False, "message": "Некоректний ID"}), 400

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
        "statistics": {"views": 0, "likes": 0, "dislikes": 0, "comments_count": 0},
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    try:
        result = posts_collection.insert_one(new_post)
        return jsonify({
            "success": True, 
            "message": "Пост створено!", 
            "id": str(result.inserted_id)
        }), 201
    except Exception as e:
        return jsonify({"success": False, "message": f"Помилка БД: {str(e)}"}), 500

@app.route('/api/posts/<id>', methods=['PUT'])
def update_post(id):
    data = request.json
    if not data:
        return jsonify({"success": False, "message": "Дані не отримано"}), 400
    
    update_fields: Dict[str, Any] = {
        "updated_at": datetime.now()
    }
    
    if 'title' in data: update_fields['title'] = data['title']
    if 'content' in data: update_fields['content'] = data['content']
    
    if 'tags' in data:
        raw_tags = data['tags']
        tags_list = raw_tags if isinstance(raw_tags, list) else raw_tags.split(',')
        update_fields['tags'] = [str(t).strip().replace('#', '') for t in tags_list if str(t).strip()]

    try:
        result = posts_collection.update_one(
            {"_id": ObjectId(id)},
            {"$set": update_fields}
        )
        
        if result.matched_count == 0:
            return jsonify({"success": False, "message": "Пост не знайдено"}), 404
            
        return jsonify({"success": True, "message": "Пост оновлено"}), 200
    except:
        return jsonify({"success": False, "message": "Некоректний ID"}), 400

@app.route('/api/posts/<id>', methods=['DELETE'])
def delete_post(id):
    try:
        result = posts_collection.delete_one({"_id": ObjectId(id)})
        
        if result.deleted_count == 0:
            return jsonify({"success": False, "message": "Пост не знайдено"}), 404
            
        return jsonify({"success": True, "message": "Пост видалено"}), 200
    except:
        return jsonify({"success": False, "message": "Некоректний ID"}), 400

@app.route('/api/posts/<id>/like', methods=['POST'])
def like_post(id):
    posts_collection.update_one({"_id": ObjectId(id)}, {"$inc": {"statistics.likes": 1}})
    return jsonify({"success": True})

@app.route('/api/posts/<id>/dislike', methods=['POST'])
def dislike_post(id):
    posts_collection.update_one({"_id": ObjectId(id)}, {"$inc": {"statistics.dislikes": 1}})
    return jsonify({"success": True})

@app.route('/api/posts/<id>/view', methods=['POST'])
def view_post(id):
    posts_collection.update_one({"_id": ObjectId(id)}, {"$inc": {"statistics.views": 1}})
    return jsonify({"success": True})

@app.route('/api/posts/<id>/comment', methods=['POST'])
def add_comment(id):
    data = request.json
    if not data or not data.get('text'):
        return jsonify({"success": False, "message": "Коментар пустий"}), 400
    
    author = users_collection.find_one()
    if not author: author = {"_id": ObjectId(), "username": "Anonymous"}
    new_comment = {
        "comment_id": ObjectId(),
        "author": {"user_id": author['_id'], "username": author['username']},
        "text": data.get('text'),
        "created_at": datetime.now(),
        "status": "pending",
        "likes": 0
    }

    posts_collection.update_one(
        {"_id": ObjectId(id)},
        {"$push": {"comments": new_comment}, "$inc": {"statistics.comments_count": 1}}
    )
    return jsonify({"success": True})

@app.route('/api/posts/<post_id>/comments/<comment_id>/approve', methods=['POST'])
def approve_comment(post_id, comment_id):
    try:
        posts_collection.update_one(
            {"_id": ObjectId(post_id), "comments.comment_id": ObjectId(comment_id)},
            {"$set": {"comments.$.status": "approved"}}
        )
        return jsonify({"success": True})
    except:
        return jsonify({"success": False}), 400

@app.route('/analytics')
def analytics_page():
    return render_template('analytics.html')

@app.route('/api/analytics/data')
def get_analytics_data():
    tags_pipeline = [
        {"$unwind": "$tags"},
        {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5}
    ]
    top_tags = list(posts_collection.aggregate(tags_pipeline))
    top_posts = list(posts_collection.find({}, {
        "title": 1, 
        "statistics": 1
    }).sort("statistics.views", -1).limit(5))
    total_posts = posts_collection.count_documents({})
    total_views = list(posts_collection.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$statistics.views"}}}
    ]))
    total_likes = list(posts_collection.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$statistics.likes"}}}
    ]))

    stats = {
        "tags_labels": [t["_id"] for t in top_tags],
        "tags_values": [t["count"] for t in top_tags],
        "posts_labels": [p["title"][:20] + "..." for p in top_posts],
        "posts_views": [p["statistics"]["views"] for p in top_posts],
        "posts_likes": [p["statistics"]["likes"] for p in top_posts],
        "general": {
            "posts": total_posts,
            "views": total_views[0]['total'] if total_views else 0,
            "likes": total_likes[0]['total'] if total_likes else 0
        }
    }

    return jsonify(stats)

if __name__ == '__main__':
    app.run(debug=True, port=5000)