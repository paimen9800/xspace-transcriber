// App URL - change this to your deployed URL
const APP_URL = 'https://paimen.jp';

// Get URL type from extension
function getUrlType(url) {
  if (/\.m3u8/i.test(url)) return 'HLS';
  if (/\.mpd/i.test(url)) return 'DASH';
  if (/\.mp3/i.test(url)) return 'MP3';
  if (/\.m4a/i.test(url)) return 'M4A';
  if (/\.aac/i.test(url)) return 'AAC';
  if (/\.wav/i.test(url)) return 'WAV';
  if (/\.ogg/i.test(url)) return 'OGG';
  if (/\.opus/i.test(url)) return 'OPUS';
  if (/\.webm/i.test(url)) return 'WEBM';
  if (/\.flac/i.test(url)) return 'FLAC';
  return 'AUDIO';
}

// Shorten URL for display
function shortenUrl(url, maxLength = 60) {
  if (url.length <= maxLength) return url;

  const start = url.substring(0, 30);
  const end = url.substring(url.length - 25);
  return `${start}...${end}`;
}

// Copy URL to clipboard
async function copyToClipboard(url) {
  try {
    await navigator.clipboard.writeText(url);
    return true;
  } catch (err) {
    console.error('Failed to copy:', err);
    return false;
  }
}

// Render URL list
function renderUrls(urls) {
  const listEl = document.getElementById('url-list');
  const emptyEl = document.getElementById('empty-state');
  const statusEl = document.getElementById('status');

  if (urls.length === 0) {
    listEl.style.display = 'none';
    emptyEl.style.display = 'block';
    statusEl.textContent = '音声が検出されていません';
    statusEl.classList.remove('found');
    return;
  }

  listEl.style.display = 'block';
  emptyEl.style.display = 'none';
  statusEl.textContent = `${urls.length}件の音声URLを検出しました`;
  statusEl.classList.add('found');

  listEl.innerHTML = urls.map((url, index) => `
    <div class="url-item" data-url="${encodeURIComponent(url)}">
      <span class="url-type">${getUrlType(url)}</span>
      <span class="url-text">${shortenUrl(url)}</span>
      <button class="copy-btn" data-index="${index}">コピー</button>
    </div>
  `).join('');

  // Add click handlers
  listEl.querySelectorAll('.url-item').forEach(item => {
    item.addEventListener('click', async (e) => {
      if (e.target.classList.contains('copy-btn')) return;

      const url = decodeURIComponent(item.dataset.url);
      const success = await copyToClipboard(url);

      if (success) {
        item.classList.add('copied');
        setTimeout(() => item.classList.remove('copied'), 1500);
      }
    });
  });

  listEl.querySelectorAll('.copy-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.stopPropagation();
      const item = btn.closest('.url-item');
      const url = decodeURIComponent(item.dataset.url);
      const success = await copyToClipboard(url);

      if (success) {
        btn.textContent = 'OK!';
        item.classList.add('copied');
        setTimeout(() => {
          btn.textContent = 'コピー';
          item.classList.remove('copied');
        }, 1500);
      }
    });
  });
}

// Initialize
async function init() {
  // Get current tab
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  if (!tab) {
    renderUrls([]);
    return;
  }

  // Get URLs from background script
  chrome.runtime.sendMessage(
    { type: 'getUrls', tabId: tab.id },
    (response) => {
      const urls = response?.urls || [];
      // Sort by type: prefer mp3/m4a over m3u8
      urls.sort((a, b) => {
        const aScore = /\.(mp3|m4a|aac|wav)/i.test(a) ? 0 : 1;
        const bScore = /\.(mp3|m4a|aac|wav)/i.test(b) ? 0 : 1;
        return aScore - bScore;
      });
      renderUrls(urls);
    }
  );

  // Clear button
  document.getElementById('clear-btn').addEventListener('click', () => {
    chrome.runtime.sendMessage(
      { type: 'clearUrls', tabId: tab.id },
      () => {
        renderUrls([]);
      }
    );
  });

  // Open app button
  document.getElementById('open-app-btn').addEventListener('click', async () => {
    // Get first URL if available
    const urls = await new Promise(resolve => {
      chrome.runtime.sendMessage(
        { type: 'getUrls', tabId: tab.id },
        (response) => resolve(response?.urls || [])
      );
    });

    if (urls.length > 0) {
      // Copy first URL to clipboard and open app
      await copyToClipboard(urls[0]);
      chrome.tabs.create({ url: APP_URL });
    } else {
      chrome.tabs.create({ url: APP_URL });
    }
  });
}

// Run on popup open
document.addEventListener('DOMContentLoaded', init);
