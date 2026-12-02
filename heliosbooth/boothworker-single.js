/*
 * JavaScript HTML 5 Worker for BOOTH
 */

// import needed resources
importScripts("js/underscore-min.js");

importScripts("js/jscrypto/jsbn.js",
	      "js/jscrypto/jsbn2.js",
	      "js/jscrypto/sjcl.js",
	      "js/jscrypto/class.js",
	      "js/jscrypto/bigint.js",
	      "js/jscrypto/random.js",
	      "js/jscrypto/elgamal.js",
	      "js/jscrypto/sha1.js",
	      "js/jscrypto/sha2.js",
	      "js/jscrypto/helios.js");

var console = {
    'log' : function(msg) {
    	self.postMessage({'type':'log','msg':msg});
    }
};

var ELECTION = null;

function do_setup(message) {
    console.log("setting up worker");

    ELECTION = HELIOS.Election.fromJSONString(message.election);
}

function do_encrypt(message) {
    console.log("encrypting answer for question " + ELECTION.questions[message.q_num]);

    var question = ELECTION.questions[message.q_num];

    // report the progress to the page while encrypting (at most ~10 messages per second):
    // one tick per answer, plus max ticks for the overall proof, as in HELIOS.EncryptedVote
    var progress = new UTILS.PROGRESS();
    progress.addTicks(question.answers.length + (question.max != null ? question.max : 0));
    var last_sent = -1, last_sent_at = 0;
    var base_tick = progress.tick;
    progress.tick = function() {
      base_tick.call(this);
      var percent = Math.min(this.progress(), 99);
      var now = new Date().getTime();
      if (percent != last_sent && (now - last_sent_at > 100)) {
        last_sent = percent;
        last_sent_at = now;
        self.postMessage({'type': 'progress', 'q_num': message.q_num, 'id': message.id, 'progress': percent});
      }
    };

    var encrypted_answer = new HELIOS.EncryptedAnswer(question, message.answer, ELECTION.public_key, progress);

    console.log("done encrypting");

    // send the result back
    self.postMessage({
	    'type': 'result',
      'q_num': message.q_num,
		  'encrypted_answer': encrypted_answer.toJSONObject(true),
		  'id':message.id
		});
}

// receive either
// a) an election and an integer position of the question
// that this worker will be used to encrypt
// {'type': 'setup', 'election': election_json}
//
// b) an answer that needs encrypting
// {'type': 'encrypt', 'q_num': 2, 'id': id, 'answer': answer_json}
//
self.onmessage = function(event) {
    // dispatch to method
    if (event.data.type === "setup") {
        do_setup(event.data);
	} else if (event.data.type === "encrypt") {
        do_encrypt(event.data);
    }
};
