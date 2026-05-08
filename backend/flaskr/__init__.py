from flask import Flask, request, abort, jsonify
from flask_cors import CORS
import random

from models import setup_db, Question, Category, db

QUESTIONS_PER_PAGE = 10


def paginate_questions(request, selection):
    page = request.args.get('page', 1, type=int)
    start = (page - 1) * QUESTIONS_PER_PAGE
    end = start + QUESTIONS_PER_PAGE
    return [q.format() for q in selection][start:end]


def create_app(test_config=None):
    app = Flask(__name__)

    if test_config is None:
        setup_db(app)
    else:
        database_path = test_config.get('SQLALCHEMY_DATABASE_URI')
        setup_db(app, database_path=database_path)

    # Allow all origins for cross-domain requests
    CORS(app, origins='*')

    with app.app_context():
        db.create_all()

    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,true')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

    # ---------------------------------------------------------------------------
    # GET /categories
    # ---------------------------------------------------------------------------
    @app.route('/categories')
    def get_categories():
        """Return all categories as a {id: type} dictionary."""
        categories = Category.query.order_by(Category.id).all()
        if not categories:
            abort(404)
        return jsonify({
            'success': True,
            'categories': {str(cat.id): cat.type for cat in categories}
        })

    # ---------------------------------------------------------------------------
    # GET /questions?page=<int>
    # ---------------------------------------------------------------------------
    @app.route('/questions')
    def get_questions():
        """Return paginated questions with total count, categories, and current category."""
        selection = Question.query.order_by(Question.id).all()
        current_questions = paginate_questions(request, selection)
        if not current_questions:
            abort(404)

        categories = Category.query.order_by(Category.id).all()
        return jsonify({
            'success': True,
            'questions': current_questions,
            'total_questions': len(selection),
            'categories': {str(cat.id): cat.type for cat in categories},
            'current_category': None
        })

    # ---------------------------------------------------------------------------
    # DELETE /questions/<id>
    # ---------------------------------------------------------------------------
    @app.route('/questions/<int:question_id>', methods=['DELETE'])
    def delete_question(question_id):
        """Delete a question by ID."""
        question = Question.query.filter(Question.id == question_id).one_or_none()
        if question is None:
            abort(404)
        question.delete()
        return jsonify({
            'success': True,
            'deleted': question_id
        })

    # ---------------------------------------------------------------------------
    # POST /questions  — create a new question OR search by term
    # ---------------------------------------------------------------------------
    @app.route('/questions', methods=['POST'])
    def create_or_search_question():
        """Create a new question, or search questions by searchTerm substring."""
        body = request.get_json()
        if body is None:
            abort(400)

        search_term = body.get('searchTerm', None)

        if search_term is not None:
            # Search path
            selection = Question.query.filter(
                Question.question.ilike(f'%{search_term}%')
            ).order_by(Question.id).all()
            return jsonify({
                'success': True,
                'questions': [q.format() for q in selection],
                'total_questions': len(selection),
                'current_category': None
            })

        # Create path
        question_text = body.get('question', None)
        answer = body.get('answer', None)
        category = body.get('category', None)
        difficulty = body.get('difficulty', None)

        if not all([question_text, answer, category, difficulty]):
            abort(422)

        try:
            new_question = Question(
                question=question_text,
                answer=answer,
                category=str(category),
                difficulty=int(difficulty)
            )
            new_question.insert()
            return jsonify({
                'success': True,
                'created': new_question.id
            })
        except Exception:
            abort(422)

    # ---------------------------------------------------------------------------
    # GET /categories/<id>/questions
    # ---------------------------------------------------------------------------
    @app.route('/categories/<int:category_id>/questions')
    def get_questions_by_category(category_id):
        """Return all questions belonging to a given category."""
        category = Category.query.filter(Category.id == category_id).one_or_none()
        if category is None:
            abort(404)

        questions = Question.query.filter(
            Question.category == str(category_id)
        ).order_by(Question.id).all()

        return jsonify({
            'success': True,
            'questions': [q.format() for q in questions],
            'total_questions': len(questions),
            'current_category': category.type
        })

    # ---------------------------------------------------------------------------
    # POST /quizzes
    # ---------------------------------------------------------------------------
    @app.route('/quizzes', methods=['POST'])
    def play_quiz():
        """Return a random question from the selected category not in previous_questions."""
        body = request.get_json()
        if body is None:
            abort(400)

        previous_questions = body.get('previous_questions', [])
        quiz_category = body.get('quiz_category', None)

        if quiz_category is None:
            abort(400)

        try:
            category_id = int(quiz_category.get('id', 0))
        except (ValueError, TypeError):
            category_id = 0

        if category_id == 0:
            available = Question.query.filter(
                Question.id.notin_(previous_questions)
            ).all()
        else:
            available = Question.query.filter(
                Question.category == str(category_id),
                Question.id.notin_(previous_questions)
            ).all()

        next_question = random.choice(available).format() if available else None

        return jsonify({
            'success': True,
            'question': next_question
        })

    # ---------------------------------------------------------------------------
    # Error handlers
    # ---------------------------------------------------------------------------
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'success': False, 'error': 400, 'message': 'bad request'}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'success': False, 'error': 404, 'message': 'resource not found'}), 404

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({'success': False, 'error': 422, 'message': 'unprocessable'}), 422

    @app.errorhandler(500)
    def server_error(error):
        return jsonify({'success': False, 'error': 500, 'message': 'internal server error'}), 500

    return app
