"""
Forms for Helios
"""

from django import forms
from django.conf import settings

from .fields import DateTimeLocalField
from .models import Election


class ElectionForm(forms.Form):
  short_name = forms.SlugField(max_length=40, label='Nome breve', help_text='senza spazi, farà parte dell\'indirizzo dell\'elezione, ad esempio consiglio-istituto-2026')
  name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'size':60}), label='Nome', help_text='il nome completo dell\'elezione, ad esempio Elezioni del Consiglio di Istituto 2026')
  description = forms.CharField(label='Descrizione', max_length=4000, widget=forms.Textarea(attrs={'cols': 70, 'wrap': 'soft'}), required=False)
  election_type = forms.ChoiceField(label="Tipo", choices = Election.ELECTION_TYPES)
  use_voter_aliases = forms.BooleanField(required=False, initial=False, label='Usa pseudonimi per i votanti', help_text='se attivo, nel registro delle schede i nomi dei votanti sono sostituiti da pseudonimi, ad esempio "V12"')
  #use_advanced_audit_features = forms.BooleanField(required=False, initial=True, help_text='disable this only if you want a simple election with reduced security but a simpler user interface')
  randomize_answer_order = forms.BooleanField(required=False, initial=False, label='Ordine casuale delle risposte', help_text='attivalo se vuoi che le risposte compaiano in ordine casuale per ogni votante')
  private_p = forms.BooleanField(required=False, initial=False, label="Privata?", help_text='Un\'elezione privata è visibile solo ai votanti registrati.')
  help_email = forms.CharField(required=False, initial="", label="Indirizzo email per assistenza", help_text='Un indirizzo email a cui i votanti possono scrivere se hanno bisogno di aiuto.')
  
  if settings.ALLOW_ELECTION_INFO_URL:
    election_info_url = forms.CharField(required=False, initial="", label="Indirizzo del documento informativo", help_text="l'indirizzo di un documento PDF con informazioni aggiuntive sull'elezione, ad esempio i profili e i programmi dei candidati")
  
  # times
  voting_starts_at = DateTimeLocalField(label='Inizio della votazione', help_text = 'data e ora UTC di inizio della votazione (UTC = ora italiana meno 1 ora d\'inverno, meno 2 d\'estate)',
                                   required=False)
  voting_ends_at = DateTimeLocalField(label='Fine della votazione', help_text = 'data e ora UTC di fine della votazione (UTC = ora italiana meno 1 ora d\'inverno, meno 2 d\'estate)',
                                   required=False)

class ElectionTimeExtensionForm(forms.Form):
  voting_extended_until = DateTimeLocalField(label='Votazione prorogata fino a', help_text = 'data e ora UTC fino a cui viene prorogata la votazione',
                                   required=False)
  
class EmailVotersForm(forms.Form):
  subject = forms.CharField(label='Oggetto', max_length=80)
  body = forms.CharField(label='Testo', max_length=4000, widget=forms.Textarea)
  send_to = forms.ChoiceField(label="Destinatari", initial="all", choices= [('all', 'tutti i votanti'), ('voted', 'i votanti che hanno già votato'), ('not-voted', 'i votanti che non hanno ancora votato')])

  # placeholders shown in the email preview, which voters would receive literally
  PREVIEW_PLACEHOLDERS = ['<SUBJECT>', '<BODY>', '<VOTER_NAME>', '<VOTER_LOGIN_ID>', '<VOTER_PASSWORD>', '<SMART_TRACKER>']

  def clean(self):
    cleaned_data = super().clean()
    for field in ['subject', 'body']:
      placeholders = [p for p in self.PREVIEW_PLACEHOLDERS if p in cleaned_data.get(field, '')]
      if placeholders:
        self.add_error(field, "Rimuovi %s: compare solo nell'anteprima e i votanti lo riceverebbero così com'è. Helios inserisce da solo i dati di ciascun votante, quindi questo spazio è solo per il tuo messaggio." % ", ".join(placeholders))
    return cleaned_data

class TallyNotificationEmailForm(forms.Form):
  subject = forms.CharField(label='Oggetto', max_length=80)
  body = forms.CharField(label='Testo', max_length=2000, widget=forms.Textarea, required=False)
  send_to = forms.ChoiceField(label="Destinatari", choices= [('all', 'tutti i votanti'), ('voted', 'solo i votanti che hanno votato'), ('none', 'nessuno -- sei sicuro?')])

class VoterPasswordForm(forms.Form):
  voter_id = forms.CharField(max_length=50, label="ID di votante")
  password = forms.CharField(label="Password", widget=forms.PasswordInput(), max_length=100)

class VoterPasswordResendForm(forms.Form):
  voter_id = forms.CharField(max_length=50, label="ID di votante", help_text="Inserisci l'ID di votante che ti è stato assegnato per questa elezione")

