// Upwork Job Tiles Scraper Bookmarklet
// Minified version below — this is the readable source.
//
// To install: copy the minified one-liner from bookmarklet-install.txt
// into a browser bookmark's URL field.
//
// What it does:
// 1. Detects page type (recommended jobs vs search results)
// 2. Extracts all job tile elements' outerHTML
// 3. Prompts for a filename label
// 4. Downloads as: {label}-{unix_timestamp}.html

(function () {
  // Detect page type and grab tiles (filter out skeleton/placeholder elements)
  var sections = document.querySelectorAll('section.air3-card-section[data-ev-opening_uid]');
  var articles = document.querySelectorAll('article.job-tile[data-ev-job-uid]');

  var tiles, pageType;
  if (sections.length > 0) {
    tiles = sections;
    pageType = 'recommended';
  } else if (articles.length > 0) {
    tiles = articles;
    pageType = 'search';
  } else {
    alert('No job tiles found on this page.\n\nLooking for:\n- section.air3-card-section (recommended)\n- article.job-tile (search results)');
    return;
  }

  // Prompt for filename label
  var label = prompt(
    'Found ' + tiles.length + ' ' + pageType + ' job tiles.\n\nEnter a filename label (e.g. "ai-ml" or "algo-trading"):',
    ''
  );
  if (!label) return;

  // Sanitize label: lowercase, replace spaces/special chars with hyphens
  label = label.toLowerCase().replace(/[^a-z0-9\-]/g, '-').replace(/-+/g, '-').replace(/^-|-$/g, '');

  // Build HTML content — wrap tiles in a container div
  var html = '<div class="scraped-job-tiles" data-page-type="' + pageType + '" data-count="' + tiles.length + '">\n';
  for (var i = 0; i < tiles.length; i++) {
    html += tiles[i].outerHTML + '\n';
  }
  html += '</div>';

  // Generate filename with unix timestamp
  var timestamp = Math.floor(Date.now() / 1000);
  var filename = label + '-' + timestamp + '.html';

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

  console.log('[Upwork Scraper] Downloaded ' + tiles.length + ' ' + pageType + ' tiles as ' + filename);
})();
