"""
Background tasks for Helios, run by the database task worker

2010-08-01
ben@adida.net
"""
import copy
import logging
from django.conf import settings
from django.urls import reverse
from django_tasks import task
from urllib.parse import urlparse

from . import signals
from .models import CastVote, Election, Voter, VoterFile, EmailOptOut
from .view_utils import render_text_template


@task(priority=10)  # ahead of bulk voter emails
def cast_vote_verify_and_store(cast_vote_id, status_update_message=None, **kwargs):
    cast_vote = CastVote.objects.get(id=cast_vote_id)
    result = cast_vote.verify_and_store()

    voter = cast_vote.voter
    election = voter.election
    user = voter.get_user()

    if result:
        # send the signal
        signals.vote_cast.send(sender=election, election=election, user=user, voter=voter, cast_vote=cast_vote)

        if status_update_message and user.can_update_status():
            user.update_status(status_update_message)
    else:
        logger = logging.getLogger(__name__)
        logger.error("Failed to verify and store %d" % cast_vote_id)


@task()
def voters_email(election_id, subject_template, body_template, extra_vars={},
                 voter_constraints_include=None, voter_constraints_exclude=None):
    """
    voter_constraints_include are conditions on including voters
    voter_constraints_exclude are conditions on excluding voters
    """
    election = Election.objects.get(id=election_id)

    # select the right list of voters
    voters = election.voter_set.all()
    if voter_constraints_include:
        voters = voters.filter(**voter_constraints_include)
    if voter_constraints_exclude:
        voters = voters.exclude(**voter_constraints_exclude)

    for voter in voters:
        single_voter_email.enqueue(voter.uuid, subject_template, body_template, extra_vars)


@task()
def voters_notify(election_id, notification_template, extra_vars={}):
    election = Election.objects.get(id=election_id)
    for voter in election.voter_set.all():
        single_voter_notify.enqueue(voter.uuid, notification_template, extra_vars)


@task()
def single_voter_email(voter_uuid, subject_template, body_template, extra_vars={}):
    voter = Voter.objects.get(uuid=voter_uuid)
    
    # Check if voter email is opted out
    voter_email = voter.voter_email or (voter.user and voter.user.user_id)
    if voter_email and EmailOptOut.is_opted_out(voter_email):
        logger = logging.getLogger(__name__)
        logger.info(f"Skipping email to opted-out voter {voter.uuid}")
        return

    the_vars = copy.copy(extra_vars)
    the_vars.update({'election': voter.election})
    the_vars.update({'voter': voter})
    
    subject = render_text_template(subject_template, the_vars)
    body = render_text_template(body_template, the_vars)

    voter.send_message(subject, body)


@task()
def single_voter_notify(voter_uuid, notification_template, extra_vars={}):
    voter = Voter.objects.get(uuid=voter_uuid)

    the_vars = copy.copy(extra_vars)
    the_vars.update({'voter': voter})

    notification = render_text_template(notification_template, the_vars)

    voter.send_notification(notification)


@task()
def election_compute_tally(election_id):
    election = Election.objects.get(id=election_id)
    election.compute_tally()

    election_notify_admin.enqueue(election_id=election_id,
                                subject="Spoglio cifrato calcolato",
                                body="""
Il conteggio cifrato dell'elezione %s è stato calcolato.

--
Helios
""" % election.name)

    if election.has_helios_trustee():
        tally_helios_decrypt.enqueue(election_id=election.id)


@task()
def tally_helios_decrypt(election_id):
    election = Election.objects.get(id=election_id)
    election.helios_trustee_decrypt()
    election_notify_admin.enqueue(election_id=election_id,
                                subject='Decifrazione di Helios',
                                body="""
Helios ha decifrato la sua parte dello spoglio
per l'elezione %s.

--
Helios
""" % election.name)


@task()
def voter_file_process(voter_file_id):
    voter_file = VoterFile.objects.get(id=voter_file_id)
    # a requeued task may find the file already processed; reprocessing would reset its counts
    if voter_file.processing_finished_at:
        return
    voter_file.process()

    skipped = ""
    if voter_file.num_skipped:
        skipped = """
%s del file non %s aggiunt%s, perché quei votanti erano già
nell'elenco dei votanti (o compaiono due volte nel file), oppure hanno rifiutato
le email di Helios. I votanti che hanno rifiutato le email sono elencati in un'email a parte.
""" % ("1 riga" if voter_file.num_skipped == 1 else "%d righe" % voter_file.num_skipped,
       "è stata" if voter_file.num_skipped == 1 else "sono state",
       "a" if voter_file.num_skipped == 1 else "e")

    election_notify_admin.enqueue(election_id=voter_file.election.id,
                                subject='File dei votanti elaborato',
                                body="""
Il file dei votanti caricato per l'elezione %s
è stato elaborato.

%s.
%s
--
Helios
""" % (voter_file.election.name,
       "È stato creato 1 votante" if voter_file.num_voters == 1 else "Sono stati creati %d votanti" % voter_file.num_voters,
       skipped))


@task()
def notify_admin_opted_out_voters(election_id, opted_out_voters):
    election = Election.objects.get(id=election_id)
    
    if not opted_out_voters:
        return
    
    subject = f"Votanti non aggiunti all'elezione {election.name} (hanno rifiutato le email)"
    
    body = f"""
I seguenti {len(opted_out_voters)} votanti non sono stati aggiunti all'elezione "{election.name}"
perché hanno rifiutato di ricevere le email di Helios:

"""
    
    for voter in opted_out_voters:
        body += f"- {voter['name']} ({voter['email']}) [ID: {voter['voter_id']}, tipo: {voter['voter_type']}]\n"
    
    optin_path = reverse('optin_form')
    optin_url = f"{settings.URL_HOST}{optin_path}"
    
    body += f"""

Questi votanti dovranno riaccettare le email prima di poter essere aggiunti alle elezioni.
Possono farlo qui: {optin_url}

--
Helios
"""
    
    election.admin.send_message(subject, body)


@task()
def election_notify_admin(election_id, subject, body):
    election = Election.objects.get(id=election_id)
    election.admin.send_message(subject, body)
