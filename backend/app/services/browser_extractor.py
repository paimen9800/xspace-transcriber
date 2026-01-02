"""
Browser-based media URL extractor using Playwright
Handles SPA sites like UTAGE that require JavaScript rendering
"""
import asyncio
import re
from typing import List, Optional
from playwright.async_api import async_playwright, Page, Request


class BrowserMediaExtractor:
    """Extract media URLs from JavaScript-rendered pages using headless browser"""

    # Media file patterns to detect
    MEDIA_PATTERNS = [
        r'\.ts(\?|$)',      # HLS segments
        r'\.m3u8(\?|$)',    # HLS playlists
        r'\.mp3(\?|$)',     # MP3 audio
        r'\.m4a(\?|$)',     # M4A audio
        r'\.aac(\?|$)',     # AAC audio
        r'\.wav(\?|$)',     # WAV audio
        r'\.ogg(\?|$)',     # OGG audio
        r'\.opus(\?|$)',    # Opus audio
        r'\.mp4(\?|$)',     # MP4 video
        r'\.webm(\?|$)',    # WebM video
    ]

    # Patterns to exclude (tracking, analytics, etc.)
    EXCLUDE_PATTERNS = [
        r'google-analytics\.com',
        r'googletagmanager\.com',
        r'facebook\.com',
        r'twitter\.com',
        r'\.gif(\?|$)',
        r'\.png(\?|$)',
        r'\.jpg(\?|$)',
        r'\.jpeg(\?|$)',
        r'\.svg(\?|$)',
        r'\.css(\?|$)',
        r'\.js(\?|$)',
    ]

    def __init__(self, timeout: int = 60000, wait_after_load: int = 8000):
        """
        Initialize the extractor

        Args:
            timeout: Page load timeout in milliseconds
            wait_after_load: Time to wait after page load to capture lazy-loaded content
        """
        self.timeout = timeout
        self.wait_after_load = wait_after_load

    def _is_media_url(self, url: str) -> bool:
        """Check if URL matches media file patterns"""
        # Check exclusions first
        for pattern in self.EXCLUDE_PATTERNS:
            if re.search(pattern, url, re.IGNORECASE):
                return False

        # Check media patterns
        for pattern in self.MEDIA_PATTERNS:
            if re.search(pattern, url, re.IGNORECASE):
                return True

        return False

    async def extract_media_urls(
        self,
        page_url: str,
        click_play_button: bool = True
    ) -> List[str]:
        """
        Open page in headless browser and extract media URLs from network requests

        Args:
            page_url: URL of the page to analyze
            click_play_button: Whether to try clicking play buttons

        Returns:
            List of detected media URLs
        """
        media_urls: List[str] = []
        seen_urls: set = set()

        async def handle_request(request: Request):
            """Capture media URLs from network requests"""
            url = request.url
            if url not in seen_urls and self._is_media_url(url):
                seen_urls.add(url)
                media_urls.append(url)
                print(f"[BrowserExtractor] Detected media request: {url[:100]}...")

        async def handle_response(response):
            """Capture media URLs from responses"""
            url = response.url
            if url not in seen_urls and self._is_media_url(url):
                seen_urls.add(url)
                media_urls.append(url)
                print(f"[BrowserExtractor] Detected media response: {url[:100]}...")

        async with async_playwright() as p:
            # Launch headless browser
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-gpu',
                    '--autoplay-policy=no-user-gesture-required',
                ]
            )

            try:
                # Create new page with request interception
                context = await browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1280, 'height': 720},
                )
                page = await context.new_page()

                # Listen for network requests and responses
                page.on('request', handle_request)
                page.on('response', handle_response)

                print(f"[BrowserExtractor] Opening page: {page_url}")

                # Navigate to page
                try:
                    await page.goto(page_url, timeout=self.timeout, wait_until='networkidle')
                except Exception as e:
                    print(f"[BrowserExtractor] Page load warning: {e}")
                    # Continue even if timeout - page might still be usable

                # Wait for dynamic content
                await page.wait_for_timeout(self.wait_after_load)

                # Try to click play button if requested
                if click_play_button:
                    await self._try_click_play_buttons(page)
                    # Wait for media to start loading
                    await page.wait_for_timeout(5000)

                # Try to find video/audio src directly from DOM
                try:
                    dom_urls = await page.evaluate('''() => {
                        const urls = [];
                        document.querySelectorAll('video, audio').forEach(el => {
                            if (el.src) urls.push(el.src);
                            if (el.currentSrc) urls.push(el.currentSrc);
                        });
                        document.querySelectorAll('source').forEach(el => {
                            if (el.src) urls.push(el.src);
                        });
                        // Check iframes
                        document.querySelectorAll('iframe').forEach(iframe => {
                            try {
                                const doc = iframe.contentDocument;
                                if (doc) {
                                    doc.querySelectorAll('video, audio, source').forEach(el => {
                                        if (el.src) urls.push(el.src);
                                        if (el.currentSrc) urls.push(el.currentSrc);
                                    });
                                }
                            } catch(e) {}
                        });
                        return urls;
                    }''')
                    for url in dom_urls:
                        if url and url not in seen_urls and self._is_media_url(url):
                            seen_urls.add(url)
                            media_urls.append(url)
                            print(f"[BrowserExtractor] Found in DOM: {url[:100]}...")
                except Exception as e:
                    print(f"[BrowserExtractor] DOM extraction warning: {e}")

                # Save screenshot for debugging
                try:
                    screenshot_path = "/tmp/utage_debug.png"
                    await page.screenshot(path=screenshot_path)
                    print(f"[BrowserExtractor] Saved debug screenshot to {screenshot_path}")

                    # Also log the page HTML structure
                    page_content = await page.content()
                    print(f"[BrowserExtractor] Page content length: {len(page_content)} chars")

                    # Check for iframes
                    frames = page.frames
                    print(f"[BrowserExtractor] Found {len(frames)} frames")
                    for frame in frames:
                        print(f"[BrowserExtractor] Frame URL: {frame.url}")
                except Exception as e:
                    print(f"[BrowserExtractor] Debug capture error: {e}")

                print(f"[BrowserExtractor] Found {len(media_urls)} media URLs total")

            finally:
                await browser.close()

        return media_urls

    async def _try_click_play_buttons(self, page: Page):
        """Try to click various play button selectors"""
        play_selectors = [
            # Common play button selectors
            '[data-play-button]',
            '.play-button',
            '.play-btn',
            '.player-play',
            'button[aria-label*="再生"]',
            'button[aria-label*="play"]',
            'button:has-text("再生")',
            'button:has-text("Play")',
            '.vjs-big-play-button',  # Video.js
            '.plyr__control--overlaid',  # Plyr
            '.mejs__overlay-play',  # MediaElement.js
            # UTAGE specific
            '.video-player button',
            '.audio-player button',
            '[class*="play"]',
            # Try clicking on video/audio elements directly
            'video',
            'audio',
            # iframes containing video
            'iframe',
        ]

        clicked = False
        for selector in play_selectors:
            try:
                element = page.locator(selector).first
                if await element.is_visible(timeout=1000):
                    print(f"[BrowserExtractor] Clicking element: {selector}")
                    await element.click(force=True)
                    clicked = True
                    await page.wait_for_timeout(2000)  # Wait after each click
            except Exception:
                continue

        if not clicked:
            print("[BrowserExtractor] No clickable elements found, trying to scroll")
            try:
                await page.evaluate("window.scrollTo(0, 500)")
                await page.wait_for_timeout(2000)
            except Exception:
                pass

    async def extract_first_ts_url(self, page_url: str) -> Optional[str]:
        """
        Extract the first .ts segment URL from a page

        This is optimized for UTAGE-like sites that use HLS streaming

        Returns:
            First .ts URL found, or None if not found
        """
        media_urls = await self.extract_media_urls(page_url, click_play_button=True)

        # Prioritize .ts files (HLS segments)
        for url in media_urls:
            if re.search(r'\.ts(\?|$)', url, re.IGNORECASE):
                return url

        # Fall back to .m3u8 (HLS playlist)
        for url in media_urls:
            if re.search(r'\.m3u8(\?|$)', url, re.IGNORECASE):
                return url

        # If no media URLs found, try UTAGE-specific extraction
        if not media_urls:
            utage_url = await self._extract_utage_url(page_url)
            if utage_url:
                return utage_url

        # Return any media URL
        return media_urls[0] if media_urls else None

    async def _extract_utage_url(self, page_url: str) -> Optional[str]:
        """
        UTAGE-specific extraction: find thumbnail URL and construct .ts URL from it

        UTAGE stores thumbnails and videos at the same base path:
        - Thumbnail: https://s3.ap-northeast-1.wasabisys.com/utagesystem-video/{id1}/{id2}/thumbnail.jpg
        - Video: https://s3.ap-northeast-1.wasabisys.com/utagesystem-video/{id1}/{id2}/video0001.ts
        """
        import httpx

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )

            try:
                page = await browser.new_page()
                await page.goto(page_url, timeout=60000, wait_until='networkidle')
                await page.wait_for_timeout(5000)

                content = await page.content()

                # Look for wasabisys.com URLs in the page content
                pattern = r'(https?://[^"\'\s<>]*wasabisys\.com/utagesystem-video/[^"\'\s<>]+)'
                matches = re.findall(pattern, content)

                print(f"[UTAGE] Found {len(matches)} wasabisys URLs")

                for match in matches:
                    # Extract base path (remove filename)
                    if '/thumbnail' in match or '/video' in match:
                        # Get the directory path
                        base_path = re.sub(r'/[^/]+\.(jpg|png|ts|m3u8).*$', '', match)
                        ts_url = f"{base_path}/video0001.ts"

                        print(f"[UTAGE] Trying constructed URL: {ts_url}")

                        # Verify the URL is accessible
                        async with httpx.AsyncClient(timeout=10.0) as client:
                            try:
                                response = await client.head(ts_url)
                                if response.status_code == 200:
                                    print(f"[UTAGE] Found valid .ts URL: {ts_url}")
                                    return ts_url
                            except Exception as e:
                                print(f"[UTAGE] URL check failed: {e}")

            finally:
                await browser.close()

        return None


# Singleton instance
_extractor: Optional[BrowserMediaExtractor] = None


def get_browser_extractor() -> BrowserMediaExtractor:
    """Get or create the browser extractor singleton"""
    global _extractor
    if _extractor is None:
        _extractor = BrowserMediaExtractor()
    return _extractor
