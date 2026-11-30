"""
Test delle domande "lista + preferenze" (helios/list_preferences.py)
"""
import copy
import math

from django.test import SimpleTestCase

from helios import list_preferences as lp


SAMPLE_TEXT = """
# Lista 1 - Rinnovamento
Mario Rossi
Anna Bianchi
Luca Verdi

# Lista 2 - Futuro
Giulia Neri
Paolo Gialli
"""


class ParseListsTests(SimpleTestCase):
  def test_parses_lists_and_candidates(self):
    lists = lp.parse_lists_text(SAMPLE_TEXT)

    self.assertEqual(lists, [
      {'name': 'Lista 1 - Rinnovamento', 'candidates': ['Mario Rossi', 'Anna Bianchi', 'Luca Verdi']},
      {'name': 'Lista 2 - Futuro', 'candidates': ['Giulia Neri', 'Paolo Gialli']},
    ])

  def test_roundtrip_through_text(self):
    lists = lp.parse_lists_text(SAMPLE_TEXT)
    self.assertEqual(lp.parse_lists_text(lp.lists_to_text(lists)), lists)

  def test_ignores_blank_lines_and_surrounding_spaces(self):
    lists = lp.parse_lists_text("\n  #   Lista A  \n\n   Candidato Uno   \n\n")
    self.assertEqual(lists, [{'name': 'Lista A', 'candidates': ['Candidato Uno']}])

  def test_list_without_candidates_is_allowed(self):
    lists = lp.parse_lists_text("# Solo lista")
    self.assertEqual(lists, [{'name': 'Solo lista', 'candidates': []}])

  def test_candidate_before_any_list_is_an_error(self):
    with self.assertRaisesMessage(lp.ListPreferencesError, 'Riga 1'):
      lp.parse_lists_text("Mario Rossi\n# Lista 1")

  def test_list_without_name_is_an_error(self):
    with self.assertRaisesMessage(lp.ListPreferencesError, 'manca il nome della lista'):
      lp.parse_lists_text("#\nMario Rossi")

  def test_no_lists_is_an_error(self):
    for text in ['', '   \n\n', None]:
      with self.assertRaisesMessage(lp.ListPreferencesError, 'almeno una lista'):
        lp.parse_lists_text(text)

  def test_duplicate_list_names_are_an_error(self):
    with self.assertRaisesMessage(lp.ListPreferencesError, 'piu\' di una volta'):
      lp.parse_lists_text("# Lista 1\nA\n# lista 1\nB")

  def test_duplicate_candidate_in_the_same_list_is_an_error(self):
    with self.assertRaisesMessage(lp.ListPreferencesError, 'piu\' di una volta'):
      lp.parse_lists_text("# Lista 1\nMario Rossi\nmario rossi")

  def test_angle_brackets_are_refused(self):
    for text in ["# Lista <b>1</b>\nMario", "# Lista 1\nMario <script>"]:
      with self.assertRaisesMessage(lp.ListPreferencesError, 'simboli'):
        lp.parse_lists_text(text)

  def test_same_candidate_name_in_different_lists_is_allowed(self):
    lists = lp.parse_lists_text("# Lista 1\nMario Rossi\n# Lista 2\nMario Rossi")
    self.assertEqual(len(lists), 2)


class GenerateCombosTests(SimpleTestCase):
  def lists(self, *sizes):
    return [{'name': 'L%d' % i, 'candidates': ['c%d' % j for j in range(n)]} for i, n in enumerate(sizes)]

  def test_counts_match_the_formula(self):
    for n in [0, 1, 2, 5, 10]:
      for k in [1, 2, 3]:
        expected = 1 + sum(math.comb(n, j) for j in range(1, k + 1))
        self.assertEqual(lp.count_answers(self.lists(n), k), expected, (n, k))

  def test_worst_case_measured_for_the_booth(self):
    # 4 liste da 10 candidati con 2 preferenze: le 224 risposte provate su telefono
    self.assertEqual(lp.count_answers(self.lists(10, 10, 10, 10), 2), 224)

  def test_order_is_list_then_singles_then_pairs(self):
    combos = lp.generate_combos(self.lists(3, 1), 2)
    self.assertEqual(combos, [
      [0, []], [0, [0]], [0, [1]], [0, [2]], [0, [0, 1]], [0, [0, 2]], [0, [1, 2]],
      [1, []], [1, [0]],
    ])

  def test_one_preference_has_no_pairs(self):
    combos = lp.generate_combos(self.lists(3), 1)
    self.assertEqual(combos, [[0, []], [0, [0]], [0, [1]], [0, [2]]])

  def test_every_combination_stays_in_one_list(self):
    lists = self.lists(4, 3, 5)
    for list_index, chosen in lp.generate_combos(lists, 3):
      self.assertTrue(all(0 <= c < len(lists[list_index]['candidates']) for c in chosen))
      self.assertEqual(len(set(chosen)), len(chosen))

  def test_combinations_are_unique(self):
    combos = lp.generate_combos(self.lists(6, 6), 2)
    as_tuples = [(l, tuple(c)) for l, c in combos]
    self.assertEqual(len(as_tuples), len(set(as_tuples)))


class BuildQuestionTests(SimpleTestCase):
  def setUp(self):
    self.lists = lp.parse_lists_text(SAMPLE_TEXT)

  def test_builds_a_standard_helios_question(self):
    q = lp.build_question('Elezione dei rappresentanti', self.lists, 2)

    # 2 liste: (1 + 3 + 3) + (1 + 2 + 1) combinazioni
    self.assertEqual(len(q['answers']), 11)
    self.assertEqual(len(q['answer_urls']), 11)
    self.assertEqual((q['min'], q['max']), (0, 1))
    self.assertEqual(q['choice_type'], 'approval')
    self.assertEqual(q['tally_type'], 'homomorphic')
    self.assertFalse(q['randomize_answer_order'])
    self.assertEqual(q['list_preferences']['max_preferences'], 2)
    self.assertEqual(len(q['list_preferences']['combos']), 11)

  def test_answer_labels(self):
    q = lp.build_question('Domanda', self.lists, 2)
    self.assertEqual(q['answers'][0], 'Lista 1 - Rinnovamento: solo lista')
    self.assertEqual(q['answers'][1], 'Lista 1 - Rinnovamento: Mario Rossi')
    self.assertEqual(q['answers'][4], 'Lista 1 - Rinnovamento: Mario Rossi e Anna Bianchi')
    self.assertEqual(q['answers'][-1], 'Lista 2 - Futuro: Giulia Neri e Paolo Gialli')

  def test_question_text_is_required(self):
    for text in ['', '   ', None]:
      with self.assertRaisesMessage(lp.ListPreferencesError, 'testo della domanda'):
        lp.build_question(text, self.lists, 2)

  def test_max_preferences_must_be_between_1_and_the_limit(self):
    for bad in [0, 4, -1, True, '2', None]:
      with self.assertRaises(lp.ListPreferencesError, msg=repr(bad)):
        lp.build_question('Domanda', self.lists, bad)

  def test_too_many_answers_is_refused(self):
    big = [{'name': 'L%d' % i, 'candidates': ['c%d' % j for j in range(12)]} for i in range(5)]
    with self.assertRaisesMessage(lp.ListPreferencesError, 'troppe'):
      lp.build_question('Domanda', big, 2)

  def test_worst_case_is_accepted(self):
    worst = [{'name': 'L%d' % i, 'candidates': ['c%d' % j for j in range(10)]} for i in range(4)]
    q = lp.build_question('Domanda', worst, 2)
    self.assertEqual(len(q['answers']), 224)

  def test_does_not_share_state_with_the_input(self):
    q = lp.build_question('Domanda', self.lists, 1)
    q['list_preferences']['lists'][0]['candidates'].append('Intruso')
    self.assertNotIn('Intruso', self.lists[0]['candidates'])


class ConsistencyTests(SimpleTestCase):
  def setUp(self):
    self.question = lp.build_question('Domanda', lp.parse_lists_text(SAMPLE_TEXT), 2)

  def test_generated_question_is_consistent(self):
    self.assertTrue(lp.is_list_question(self.question))
    self.assertTrue(lp.is_consistent(self.question))

  def test_plain_question_is_not_a_list_question(self):
    plain = {'question': 'x', 'answers': ['a', 'b'], 'min': 0, 'max': 1}
    self.assertFalse(lp.is_list_question(plain))
    self.assertFalse(lp.is_consistent(plain))

  def test_tampered_questions_are_rejected(self):
    def tampered(change):
      q = copy.deepcopy(self.question)
      change(q)
      return q

    changes = {
      'answer text': lambda q: q['answers'].__setitem__(1, 'Altro'),
      'extra answer': lambda q: q['answers'].append('Extra'),
      'combo': lambda q: q['list_preferences']['combos'][1].__setitem__(0, 1),
      'max': lambda q: q.__setitem__('max', 2),
      'min': lambda q: q.__setitem__('min', 1),
      'candidate renamed': lambda q: q['list_preferences']['lists'][0]['candidates'].__setitem__(0, 'Altro'),
      'max preferences': lambda q: q['list_preferences'].__setitem__('max_preferences', 1),
      'no structure': lambda q: q['list_preferences'].pop('lists'),
    }
    for name, change in changes.items():
      self.assertFalse(lp.is_consistent(tampered(change)), name)


class AggregateResultTests(SimpleTestCase):
  def setUp(self):
    self.question = lp.build_question('Domanda', lp.parse_lists_text(SAMPLE_TEXT), 2)
    # ordine: Lista 1 = [sola, M, A, L, M+A, M+L, A+L], Lista 2 = [sola, G, P, G+P]
    self.counts = [5, 3, 2, 0, 4, 1, 1, 7, 2, 6, 3]

  def test_votes_per_list_and_preferences_per_candidate(self):
    result = lp.aggregate_result(self.question, self.counts, total_ballots=40)

    first, second = result['lists']
    self.assertEqual(first['name'], 'Lista 1 - Rinnovamento')
    self.assertEqual(first['votes'], 5 + 3 + 2 + 0 + 4 + 1 + 1)
    self.assertEqual(first['list_only'], 5)
    prefs = {c['name']: c['preferences'] for c in first['candidates']}
    self.assertEqual(prefs, {'Mario Rossi': 3 + 4 + 1, 'Anna Bianchi': 2 + 4 + 1, 'Luca Verdi': 0 + 1 + 1})

    self.assertEqual(second['votes'], 7 + 2 + 6 + 3)
    self.assertEqual(second['list_only'], 7)
    prefs = {c['name']: c['preferences'] for c in second['candidates']}
    self.assertEqual(prefs, {'Giulia Neri': 2 + 3, 'Paolo Gialli': 6 + 3})

  def test_blank_ballots_are_the_rest(self):
    result = lp.aggregate_result(self.question, self.counts, total_ballots=40)
    self.assertEqual(result['blank'], 40 - sum(self.counts))
    self.assertEqual(result['total_ballots'], 40)

  def test_blank_unknown_without_total(self):
    result = lp.aggregate_result(self.question, self.counts)
    self.assertIsNone(result['blank'])

  def test_all_zero(self):
    result = lp.aggregate_result(self.question, [0] * 11, total_ballots=0)
    self.assertEqual(result['blank'], 0)
    self.assertTrue(all(l['votes'] == 0 for l in result['lists']))


##
## Pagina amministratore, salvataggio e risultati
##

import json
import uuid as uuidlib
from unittest import mock

from django.test import Client, TestCase

from helios import models
from helios_auth.models import User


class ListQuestionViewTests(TestCase):
  fixtures = ['users.json']

  def setUp(self):
    self.user = User.objects.get(user_id='ben@adida.net', user_type='google')
    self.user.admin_p = True
    self.user.save()

    self.election, _ = models.Election.get_or_create(
      short_name='liste', name='Elezione con liste', description='d', admin=self.user)
    if not self.election.uuid:
      self.election.uuid = str(uuidlib.uuid4())
      self.election.save()

    self.client = Client()
    self.client.get("/")
    session = self.client.session
    session['user'] = {'type': self.user.user_type, 'user_id': self.user.user_id}
    session.save()

    self.url = "/helios/elections/%s/list_question" % self.election.uuid

  @property
  def csrf_token(self):
    return self.client.session['csrf_token']

  def post(self, **overrides):
    data = {'question': 'Vota una lista', 'max_preferences': '2', 'lists_text': SAMPLE_TEXT,
            'csrf_token': self.csrf_token}
    data.update(overrides)
    return self.client.post(self.url, data)

  def saved_questions(self):
    return models.Election.objects.get(pk=self.election.pk).questions

  def test_page_renders_for_the_administrator(self):
    response = self.client.get(self.url)
    self.assertContains(response, 'Liste e preferenze')
    self.assertContains(response, 'name="csrf_token"')

  def test_page_is_refused_to_other_people(self):
    anonymous = Client()
    self.assertEqual(anonymous.get(self.url).status_code, 403)

  def test_post_without_a_csrf_token_is_refused(self):
    response = self.client.post(self.url, {'question': 'x', 'max_preferences': '2', 'lists_text': SAMPLE_TEXT})
    self.assertEqual(response.status_code, 400)
    self.assertFalse(self.saved_questions())

  def test_post_saves_the_generated_question(self):
    response = self.post()
    self.assertEqual(response.status_code, 302)
    self.assertTrue(response['Location'].endswith("/helios/elections/%s/questions" % self.election.uuid))

    questions = self.saved_questions()
    self.assertEqual(len(questions), 1)
    self.assertEqual(len(questions[0]['answers']), 11)
    self.assertTrue(lp.is_list_question(questions[0]))
    self.assertTrue(lp.is_consistent(questions[0]))

  def test_invalid_input_shows_the_error_and_saves_nothing(self):
    response = self.post(lists_text="Mario Rossi\n# Lista 1")
    self.assertContains(response, 'prima di una lista')
    self.assertContains(response, 'Mario Rossi')  # the text typed is not lost
    self.assertFalse(self.saved_questions())

  def test_too_many_answers_shows_the_error(self):
    big = '\n'.join('# L%d\n%s' % (i, '\n'.join('c%d' % j for j in range(12))) for i in range(5))
    response = self.post(lists_text=big)
    self.assertContains(response, 'troppe')
    self.assertFalse(self.saved_questions())

  def test_bad_number_of_preferences_is_refused(self):
    for bad in ['0', '4', 'due', '']:
      response = self.post(max_preferences=bad)
      self.assertContains(response, 'numero massimo di preferenze', msg_prefix=bad)
    self.assertFalse(self.saved_questions())

  def test_editing_replaces_the_list_question_and_keeps_the_others(self):
    other = {'question': 'Altra', 'short_name': 'Altra', 'min': 0, 'max': 1, 'choice_type': 'approval',
             'tally_type': 'homomorphic', 'result_type': 'absolute', 'answers': ['Si', 'No'],
             'answer_urls': [None, None]}
    self.election.questions = [other]
    self.election.save()

    self.post()
    self.post(max_preferences='1')

    questions = self.saved_questions()
    self.assertEqual(len(questions), 2)
    self.assertEqual(questions[0]['question'], 'Altra')
    self.assertEqual(questions[1]['list_preferences']['max_preferences'], 1)
    self.assertEqual(len(questions[1]['answers']), 4 + 3)

  def test_edit_page_shows_the_saved_values(self):
    self.post(question='Una domanda speciale', max_preferences='1')
    response = self.client.get(self.url)
    self.assertContains(response, 'Una domanda speciale')
    self.assertContains(response, 'Giulia Neri')
    self.assertContains(response, '<option value="1" selected>')

  def test_page_is_refused_once_the_election_is_frozen(self):
    self.post()
    self.election = models.Election.objects.get(pk=self.election.pk)
    self.election.generate_trustee(__import__('helios.views', fromlist=['ELGAMAL_PARAMS']).ELGAMAL_PARAMS)
    self.election.openreg = True
    self.election.save()
    self.election.freeze()

    self.assertEqual(self.client.get(self.url).status_code, 403)
    self.assertEqual(self.post().status_code, 403)

  def test_generic_save_keeps_a_consistent_list_question(self):
    self.post()
    questions = self.saved_questions()

    response = self.client.post("/helios/elections/%s/save_questions" % self.election.uuid,
                                {'questions_json': json.dumps(questions), 'csrf_token': self.csrf_token})
    self.assertEqual(response.content.decode(), 'SUCCESS')

  def test_generic_save_refuses_a_tampered_list_question(self):
    self.post()
    questions = self.saved_questions()
    questions[0]['answers'][1] = 'Candidato inventato'

    response = self.client.post("/helios/elections/%s/save_questions" % self.election.uuid,
                                {'questions_json': json.dumps(questions), 'csrf_token': self.csrf_token})
    self.assertEqual(response.content.decode(), 'FAILURE')
    self.assertNotEqual(self.saved_questions()[0]['answers'][1], 'Candidato inventato')


class ListQuestionResultTests(TestCase):
  fixtures = ['users.json']

  def setUp(self):
    self.user = User.objects.get(user_id='ben@adida.net', user_type='google')
    self.election, _ = models.Election.get_or_create(
      short_name='risultati', name='Risultati', description='d', admin=self.user)
    plain = {'question': 'Altra', 'short_name': 'Altra', 'min': 0, 'max': 1, 'choice_type': 'approval',
             'tally_type': 'homomorphic', 'result_type': 'absolute', 'answers': ['Si', 'No'],
             'answer_urls': [None, None]}
    self.election.questions = [lp.build_question('Domanda', lp.parse_lists_text(SAMPLE_TEXT), 2), plain]
    self.counts = [5, 3, 2, 0, 4, 1, 1, 7, 2, 6, 3]
    self.election.result = [self.counts, [30, 10]]

  def pretty(self, ballots=40):
    with mock.patch.object(models.Election, 'num_cast_votes', new_callable=mock.PropertyMock, return_value=ballots):
      return self.election.pretty_result

  def test_list_question_gets_votes_per_list_and_candidate(self):
    first = self.pretty()[0]
    self.assertEqual(first['list_result']['lists'][0]['votes'], 16)
    self.assertEqual(first['list_result']['blank'], 40 - sum(self.counts))
    # nessun vincitore tra le combinazioni
    self.assertFalse(any(a['winner'] or a['tied'] for a in first['answers']))
    self.assertEqual(first['unfilled_seats'], 0)
    self.assertEqual(len(first['answers']), 11)

  def test_plain_questions_are_unchanged(self):
    second = self.pretty()[1]
    self.assertNotIn('list_result', second)
    self.assertTrue(second['answers'][0]['winner'])
