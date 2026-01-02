// Audio URL patterns to detect
const AUDIO_PATTERNS = [
  /\.(mp3|m4a|aac|wav|ogg|opus|flac|webm)(\?|$)/i,
  /\.(m3u8|mpd)(\?|$)/i,  // Streaming formats
  /\.(ts)(\?|$)/i,         // HLS segments
  /audio\//i,              // MIME type hints in URL
  /\/audio/i,              // Path hints
];

// Storage for detected URLs per tab
const detectedUrls = new Map();

// Listen for web requests
chrome.webRequest.onBeforeRequest.addListener(
  (details) => {
    const url = details.url;

    // Check if URL matches any audio pattern
    const isAudio = AUDIO_PATTERNS.some(pattern => pattern.test(url));

    if (isAudio) {
      const tabId = details.tabId;
      if (tabId > 0) {
        // Get existing URLs for this tab
        if (!detectedUrls.has(tabId)) {
          detectedUrls.set(tabId, new Set());
        }

        const tabUrls = detectedUrls.get(tabId);

        // Filter out tiny segment files (usually < 1KB requests are not main audio)
        // But keep m3u8/mpd manifests
        if (!url.includes('.ts?') || url.includes('m3u8') || url.includes('mpd')) {
          tabUrls.add(url);

          // Store in chrome.storage for popup access
          const urlArray = Array.from(tabUrls);
          chrome.storage.local.set({ [`tab_${tabId}`]: urlArray });

          // Update badge
          chrome.action.setBadgeText({
            text: urlArray.length.toString(),
            tabId: tabId
          });
          chrome.action.setBadgeBackgroundColor({
            color: '#10B981',
            tabId: tabId
          });
        }
      }
    }
  },
  { urls: ["<all_urls>"] }
);

// Clear URLs when tab is closed
chrome.tabs.onRemoved.addListener((tabId) => {
  detectedUrls.delete(tabId);
  chrome.storage.local.remove(`tab_${tabId}`);
});

// Clear URLs when tab navigates to new page
chrome.tabs.onUpdated.addListener((tabId, changeInfo) => {
  if (changeInfo.status === 'loading') {
    detectedUrls.delete(tabId);
    chrome.storage.local.remove(`tab_${tabId}`);
    chrome.action.setBadgeText({ text: '', tabId: tabId });
  }
});

// Handle messages from popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'getUrls') {
    const tabId = message.tabId;
    const urls = detectedUrls.get(tabId);
    sendResponse({ urls: urls ? Array.from(urls) : [] });
  } else if (message.type === 'clearUrls') {
    const tabId = message.tabId;
    detectedUrls.delete(tabId);
    chrome.storage.local.remove(`tab_${tabId}`);
    chrome.action.setBadgeText({ text: '', tabId: tabId });
    sendResponse({ success: true });
  }
  return true;
});
