// Upwork Application Form Filler Bookmarklet
// Fetches generated content from localhost:8787/latest.json and fills the form.
//
// Expected JSON format:
// {
//   "cover_letter": "...",
//   "question_1": "...",
//   "question_2": "..."
// }
// Questions are filled by position (question_1 = first question on page, etc.)
//
// Minified version in bookmarklet-install.txt

(function () {
  // Extract full job slug from URL: /job/~022021.../apply/
  var idMatch = window.location.pathname.match(/\/~([^\/]+)/);
  if (!idMatch) {
    alert('Could not extract job ID from URL.');
    return;
  }
  var jobId = idMatch[1];

  fetch('http://localhost:52839/' + jobId + '.json')
    .then(function (r) {
      if (!r.ok) throw new Error('Server returned ' + r.status + '. Is serve-responses running?');
      return r.json();
    })
    .then(function (data) {
      var filled = 0;

      // Helper: set textarea value and trigger Vue/React input event
      function fillTextarea(textarea, text) {
        // Use native setter to bypass Vue's reactivity wrapper
        var nativeSetter = Object.getOwnPropertyDescriptor(
          window.HTMLTextAreaElement.prototype, 'value'
        ).set;
        nativeSetter.call(textarea, text);
        textarea.dispatchEvent(new Event('input', { bubbles: true }));
        textarea.dispatchEvent(new Event('change', { bubbles: true }));
        filled++;
      }

      // Fill cover letter
      if (data.cover_letter) {
        var clLabel = document.getElementById('cover_letter_label');
        if (clLabel) {
          var clGroup = clLabel.closest('.form-group');
          var clTextarea = clGroup ? clGroup.querySelector('textarea') : null;
          if (clTextarea) {
            fillTextarea(clTextarea, data.cover_letter);
          }
        }
        // Fallback: find textarea in cover-letter-area
        if (filled === 0) {
          var clArea = document.querySelector('.cover-letter-area textarea');
          if (clArea) fillTextarea(clArea, data.cover_letter);
        }
      }

      // Fill question answers by position (question_1, question_2, ...)
      var questionGroups = document.querySelectorAll('.fe-proposal-job-questions .form-group');
      questionGroups.forEach(function (group, idx) {
        var textarea = group.querySelector('textarea');
        if (!textarea) return;
        var key = 'question_' + (idx + 1);
        if (data[key]) {
          fillTextarea(textarea, data[key]);
        }
      });

      if (filled > 0) {
        console.log('[Upwork Filler] Filled ' + filled + ' field(s)');
        // Brief visual confirmation
        var banner = document.createElement('div');
        banner.textContent = 'Filled ' + filled + ' field(s)';
        banner.style.cssText = 'position:fixed;top:10px;right:10px;background:#14a800;color:white;padding:12px 20px;border-radius:8px;z-index:99999;font-size:14px;font-weight:bold;';
        document.body.appendChild(banner);
        setTimeout(function () { banner.remove(); }, 3000);
      } else {
        alert('No fields were filled. Check that latest.json has the right format and question labels match.');
      }
    })
    .catch(function (err) {
      alert('Failed to fetch ' + jobId + '.json:\n' + err.message + '\n\nMake sure serve-responses is running and the file exists.');
    });
})();
