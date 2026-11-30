"""
Domande "lista + preferenze".

Il votante sceglie al massimo una lista e, facoltativamente, fino a N candidati
della stessa lista (N = 1, 2 o 3). Per non toccare la crittografia di Helios,
ogni scheda valida diventa una risposta di una domanda a scelta singola
(minimo 0, massimo 1: zero risposte e' la scheda bianca):

  - la sola lista;
  - la lista con un candidato;
  - la lista con due candidati (e cosi' via fino a N).

La domanda conserva, in "list_preferences", la struttura (liste, candidati e
numero massimo di preferenze) e per ogni risposta la combinazione corrispondente:
il seggio la usa per mostrare un'interfaccia semplice e lo spoglio per ricostruire
i voti per lista e le preferenze per candidato.
"""
import itertools

MAX_PREFERENCES_LIMIT = 3

# Ogni risposta costa tempo di cifratura nel seggio e di verifica sul server
# (misure: 224 risposte = circa 20 s su un telefono recente, 100 s su uno molto vecchio).
MAX_ANSWERS = 300


class ListPreferencesError(ValueError):
  """Errore nei dati inseriti dall'amministratore, con un messaggio in italiano."""
  pass


def is_list_question(question):
  return isinstance(question, dict) and isinstance(question.get('list_preferences'), dict)


def parse_lists_text(text):
  """
  Legge un testo del tipo

    # Lista 1 - Nome della lista
    Mario Rossi
    Anna Bianchi
    # Lista 2
    Luca Verdi

  Le righe che iniziano con # aprono una lista, le altre righe sono candidati.
  Restituisce [{'name': ..., 'candidates': [...]}, ...].
  """
  lists = []
  current = None

  for line_number, raw_line in enumerate((text or '').splitlines(), start=1):
    line = raw_line.strip()
    if not line:
      continue

    if line.startswith('#'):
      name = line.lstrip('#').strip()
      if not name:
        raise ListPreferencesError("Riga %d: manca il nome della lista dopo il simbolo #." % line_number)
      current = {'name': name, 'candidates': []}
      lists.append(current)
    else:
      if current is None:
        raise ListPreferencesError(
          "Riga %d: il candidato \"%s\" compare prima di una lista. Ogni lista inizia con una riga che comincia per #." % (line_number, line))
      current['candidates'].append(line)

  validate_lists(lists)
  return lists


def lists_to_text(lists):
  """L'inverso di parse_lists_text, per ripresentare i dati all'amministratore."""
  lines = []
  for l in lists:
    lines.append('# ' + l['name'])
    lines.extend(l['candidates'])
  return '\n'.join(lines) + '\n'


def validate_lists(lists):
  if not lists:
    raise ListPreferencesError("Inserisci almeno una lista.")

  for l in lists:
    for text in [l['name']] + list(l['candidates']):
      if '<' in text or '>' in text:
        raise ListPreferencesError("I nomi non possono contenere i simboli < o >: \"%s\"." % text)

  seen_lists = set()
  for l in lists:
    key = l['name'].casefold()
    if key in seen_lists:
      raise ListPreferencesError("La lista \"%s\" compare piu' di una volta." % l['name'])
    seen_lists.add(key)

    seen_candidates = set()
    for candidate in l['candidates']:
      ckey = candidate.casefold()
      if ckey in seen_candidates:
        raise ListPreferencesError("Nella lista \"%s\" il candidato \"%s\" compare piu' di una volta." % (l['name'], candidate))
      seen_candidates.add(ckey)


def generate_combos(lists, max_preferences):
  """
  Tutte le schede valide, nell'ordine: per ogni lista, la sola lista, poi un candidato,
  poi due candidati, ... Ogni combinazione e' [indice_lista, [indici_candidati]].
  """
  combos = []
  for list_index, l in enumerate(lists):
    combos.append([list_index, []])
    for how_many in range(1, max_preferences + 1):
      for chosen in itertools.combinations(range(len(l['candidates'])), how_many):
        combos.append([list_index, list(chosen)])
  return combos


def count_answers(lists, max_preferences):
  return len(generate_combos(lists, max_preferences))


def answer_label(lists, list_index, candidate_indexes):
  """Il testo con cui la combinazione compare nella revisione della scheda e nel verificatore."""
  name = lists[list_index]['name']
  if not candidate_indexes:
    return "%s: solo lista" % name
  names = [lists[list_index]['candidates'][i] for i in candidate_indexes]
  return "%s: %s" % (name, " e ".join(names))


def _check_max_preferences(max_preferences):
  if not isinstance(max_preferences, int) or isinstance(max_preferences, bool) \
      or not (1 <= max_preferences <= MAX_PREFERENCES_LIMIT):
    raise ListPreferencesError("Il numero massimo di preferenze deve essere tra 1 e %d." % MAX_PREFERENCES_LIMIT)


def build_question(question_text, lists, max_preferences):
  """La domanda di Helios (con le risposte generate) per liste e preferenze."""
  question_text = (question_text or '').strip()
  if not question_text:
    raise ListPreferencesError("Scrivi il testo della domanda.")

  validate_lists(lists)
  _check_max_preferences(max_preferences)

  combos = generate_combos(lists, max_preferences)
  if len(combos) > MAX_ANSWERS:
    raise ListPreferencesError(
      "Con questi dati le schede possibili sono %d, troppe: il massimo e' %d. "
      "Riduci i candidati o il numero di preferenze (la cifratura nel seggio diventerebbe troppo lenta)."
      % (len(combos), MAX_ANSWERS))

  answers = [answer_label(lists, list_index, chosen) for list_index, chosen in combos]

  return {
    'question': question_text,
    'short_name': question_text,
    'min': 0,
    'max': 1,
    'choice_type': 'approval',
    'tally_type': 'homomorphic',
    'result_type': 'absolute',
    'randomize_answer_order': False,
    'answers': answers,
    'answer_urls': [None] * len(answers),
    'list_preferences': {
      'max_preferences': max_preferences,
      'lists': [{'name': l['name'], 'candidates': list(l['candidates'])} for l in lists],
      'combos': combos,
    },
  }


def is_consistent(question):
  """
  Vero se la domanda corrisponde esattamente a quella che build_question genererebbe
  dalla sua struttura. Serve a rifiutare domande modificate a mano o rovinate.
  """
  try:
    lp = question['list_preferences']
    expected = build_question(question['question'], lp['lists'], lp['max_preferences'])
  except (KeyError, TypeError, ListPreferencesError):
    return False

  return (question.get('answers') == expected['answers']
          and question.get('min') == 0
          and question.get('max') == 1
          and lp.get('combos') == expected['list_preferences']['combos'])


def aggregate_result(question, counts, total_ballots=None):
  """
  Dai conteggi per combinazione ai voti per lista e alle preferenze per candidato.

  Restituisce:
    {'lists': [{'name', 'votes', 'list_only', 'candidates': [{'name', 'preferences'}]}],
     'blank': schede bianche (None se non si conosce il totale delle schede),
     'total_ballots': ...}
  """
  lp = question['list_preferences']
  combos = lp['combos']

  lists = [{'name': l['name'], 'votes': 0, 'list_only': 0,
            'candidates': [{'name': c, 'preferences': 0} for c in l['candidates']]}
           for l in lp['lists']]

  for (list_index, chosen), count in zip(combos, counts):
    entry = lists[list_index]
    entry['votes'] += count
    if not chosen:
      entry['list_only'] += count
    for candidate_index in chosen:
      entry['candidates'][candidate_index]['preferences'] += count

  blank = None
  if total_ballots is not None:
    blank = total_ballots - sum(entry['votes'] for entry in lists)

  return {'lists': lists, 'blank': blank, 'total_ballots': total_ballots}
