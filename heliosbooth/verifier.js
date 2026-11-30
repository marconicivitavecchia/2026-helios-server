// helper functions for verifying a ballot
// assumes all of Helios machinery is loaded

function verify_ballot(election_raw_json, encrypted_vote_json, status_cb) {
    var overall_result = true;
    try {
	election = HELIOS.Election.fromJSONString(election_raw_json);
	var election_hash = election.get_hash();
	status_cb("impronta dell'elezione: " + election_hash);
	
	// display ballot fingerprint
	encrypted_vote = HELIOS.EncryptedVote.fromJSONObject(encrypted_vote_json, election);
	status_cb("codice di tracciamento della scheda: " + encrypted_vote.get_hash());
	
      // check the hash
      if (election_hash == encrypted_vote.election_hash) {
          status_cb("l'impronta dell'elezione corrisponde alla scheda");
      } else {
          overall_result = false;
          status_cb("PROBLEMA: l'impronta dell'elezione non corrisponde");          
      }
      
      // display the ballot as it is claimed to be
      status_cb("Contenuto della scheda:");
      _(election.questions).each(function(q, qnum) {
	      if (q.tally_type != "homomorphic") {
		  status_cb("ATTENZIONE: il tipo di spoglio di questa domanda non è omomorfico. La verifica potrebbe fallire perché questo verificatore gestisce solo schede omomorfiche.");
	      }
        
	      var answer_pretty_list = _(encrypted_vote.encrypted_answers[qnum].answer).map(function(aindex, anum) {
		      return q.answers[aindex];
		  });
	      status_cb("Domanda n. " + (qnum+1) + " - " + q.short_name + " : " + (answer_pretty_list.length ? answer_pretty_list.join(", ") : "nessuna scelta (scheda bianca)"));
      });
      
      // verify the encryption
      if (encrypted_vote.verifyEncryption(election.questions, election.public_key)) {
          status_cb("Cifratura verificata");
      } else {
          overall_result = false;
          status_cb("PROBLEMA: la cifratura non corrisponde.");
      }
      
      // verify the proofs
      if (encrypted_vote.verifyProofs(election.public_key, function(ea_num, choice_num, result) {
      })) {
          status_cb("Prove corrette.");
      } else {
          overall_result = false;
          status_cb("PROBLEMA: le prove non sono valide.");
      }
    } catch (e) {
      status_cb('problema nella lettura dei dati dell\'elezione o della scheda (dati non validi): ' + e.toString());
      overall_result=false;
    }

    return overall_result;
}
