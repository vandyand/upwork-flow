// Upwork Application Page Scraper Bookmarklet
// Grabs the application form HTML and downloads it, named by job ID from the URL.
//
// Minified version in bookmarklet-install.txt

(function () {
  // Extract full job slug from URL: /nx/proposals/job/~022021.../apply/
  var match = window.location.pathname.match(/\/~([^\/]+)/);
  if (!match) {
    alert('Could not extract job ID from URL.\nExpected: /nx/proposals/job/~02XXXXX/apply/');
    return;
  }
  var jobId = match[1];

  // Grab the main application form container
  var form = document.querySelector('.fe-ui-application-vue');
  if (!form) {
    form = document.querySelector('[class*="fe-job-apply"]');
  }
  if (!form) {
    // Fallback: grab the main content area
    form = document.querySelector('main') || document.body;
  }

  var html = form.outerHTML;
  var filename = jobId + '.html';

  // Trigger download
  var blob = new Blob([html], { type: 'text/html' });
  var url = URL.createObjectURL(blob);
  var a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);

  console.log('[Upwork App Scraper] Downloaded application page as ' + filename);
})();
