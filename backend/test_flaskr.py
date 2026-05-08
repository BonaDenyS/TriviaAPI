import json
import unittest

from flaskr import create_app
from models import db, Question, Category


class TriviaTestCase(unittest.TestCase):
    """Test suite for the Trivia API."""

    def setUp(self):
        """Initialize app and seed test database before each test."""
        self.database_name = "trivia_test"
        self.database_user = "postgres"
        self.database_password = "password"
        self.database_host = "localhost:5432"
        self.database_path = (
            f"postgresql://{self.database_user}:{self.database_password}"
            f"@{self.database_host}/{self.database_name}"
        )

        self.app = create_app({
            "SQLALCHEMY_DATABASE_URI": self.database_path,
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "TESTING": True
        })
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            # Seed categories
            science = Category(type='Science')
            art = Category(type='Art')
            db.session.add_all([science, art])
            db.session.commit()

            # Seed questions (category stored as string FK)
            q1 = Question(question='What is the largest planet?', answer='Jupiter', category='1', difficulty=2)
            q2 = Question(question='Who painted the Mona Lisa?', answer='Leonardo da Vinci', category='2', difficulty=3)
            q3 = Question(question='What is H2O?', answer='Water', category='1', difficulty=1)
            db.session.add_all([q1, q2, q3])
            db.session.commit()

    def tearDown(self):
        """Drop all tables after each test."""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    # -------------------------------------------------------------------------
    # GET /categories
    # -------------------------------------------------------------------------
    def test_get_categories_success(self):
        res = self.client.get('/categories')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('categories', data)
        self.assertGreater(len(data['categories']), 0)

    def test_get_categories_not_found_when_empty(self):
        # Drop all category rows so the endpoint returns 404
        with self.app.app_context():
            Category.query.delete()
            db.session.commit()

        res = self.client.get('/categories')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'resource not found')

    # -------------------------------------------------------------------------
    # GET /questions
    # -------------------------------------------------------------------------
    def test_get_paginated_questions_success(self):
        res = self.client.get('/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('questions', data)
        self.assertGreater(data['total_questions'], 0)
        self.assertIn('categories', data)
        self.assertIn('current_category', data)

    def test_get_questions_beyond_valid_page_404(self):
        res = self.client.get('/questions?page=10000')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'resource not found')

    # -------------------------------------------------------------------------
    # DELETE /questions/<id>
    # -------------------------------------------------------------------------
    def test_delete_question_success(self):
        with self.app.app_context():
            question_id = Question.query.first().id

        res = self.client.delete(f'/questions/{question_id}')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['deleted'], question_id)

        # Confirm it is gone from the database
        with self.app.app_context():
            self.assertIsNone(Question.query.get(question_id))

    def test_delete_nonexistent_question_404(self):
        res = self.client.delete('/questions/99999')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'resource not found')

    # -------------------------------------------------------------------------
    # POST /questions — create
    # -------------------------------------------------------------------------
    def test_create_question_success(self):
        payload = {
            'question': 'What is the speed of light?',
            'answer': '299,792,458 m/s',
            'category': '1',
            'difficulty': 4
        }
        res = self.client.post('/questions', json=payload)
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('created', data)

    def test_create_question_missing_fields_422(self):
        # Missing answer, category, difficulty
        res = self.client.post('/questions', json={'question': 'Incomplete question'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 422)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'unprocessable')

    def test_create_question_no_body_400(self):
        res = self.client.post('/questions', content_type='application/json', data='')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'bad request')

    # -------------------------------------------------------------------------
    # POST /questions — search
    # -------------------------------------------------------------------------
    def test_search_questions_with_results(self):
        res = self.client.post('/questions', json={'searchTerm': 'planet'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertGreater(data['total_questions'], 0)
        self.assertIn('questions', data)

    def test_search_questions_no_results(self):
        res = self.client.post('/questions', json={'searchTerm': 'xyzxyzxyz_no_match'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['total_questions'], 0)
        self.assertEqual(data['questions'], [])

    def test_search_is_case_insensitive(self):
        res = self.client.post('/questions', json={'searchTerm': 'PLANET'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertGreater(data['total_questions'], 0)

    # -------------------------------------------------------------------------
    # GET /categories/<id>/questions
    # -------------------------------------------------------------------------
    def test_get_questions_by_category_success(self):
        with self.app.app_context():
            category_id = Category.query.first().id

        res = self.client.get(f'/categories/{category_id}/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('questions', data)
        self.assertIn('total_questions', data)
        self.assertIn('current_category', data)

    def test_get_questions_invalid_category_404(self):
        res = self.client.get('/categories/99999/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'resource not found')

    # -------------------------------------------------------------------------
    # POST /quizzes
    # -------------------------------------------------------------------------
    def test_play_quiz_specific_category(self):
        with self.app.app_context():
            category_id = Category.query.first().id

        res = self.client.post('/quizzes', json={
            'previous_questions': [],
            'quiz_category': {'type': 'Science', 'id': str(category_id)}
        })
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('question', data)
        self.assertIsNotNone(data['question'])

    def test_play_quiz_all_categories(self):
        res = self.client.post('/quizzes', json={
            'previous_questions': [],
            'quiz_category': {'type': 'click', 'id': 0}
        })
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn('question', data)

    def test_play_quiz_excludes_previous_questions(self):
        with self.app.app_context():
            all_ids = [q.id for q in Question.query.all()]

        # Pass every question ID as previous — should get None back
        res = self.client.post('/quizzes', json={
            'previous_questions': all_ids,
            'quiz_category': {'type': 'click', 'id': 0}
        })
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIsNone(data['question'])

    def test_play_quiz_no_body_400(self):
        res = self.client.post('/quizzes', content_type='application/json', data='')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])
        self.assertEqual(data['message'], 'bad request')

    def test_play_quiz_missing_category_400(self):
        res = self.client.post('/quizzes', json={'previous_questions': []})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])


# Make the tests conveniently executable
if __name__ == "__main__":
    unittest.main()
