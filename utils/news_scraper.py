"""
News Scraper - Fetch stock-related news from free sources
Uses Google News RSS (free, no API key required)
"""

import requests
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from rich.console import Console
from concurrent.futures import ThreadPoolExecutor, as_completed
import re
import html


class NewsScraper:
    """Fetch stock-related news from Google News RSS"""

    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

    def __init__(self):
        self.console = Console()
        self.cache: Dict[str, tuple] = {}  # ticker -> (news, timestamp)
        self.cache_duration = 1800  # 30 minutes

    def _get_final_url(self, google_url: str) -> Optional[str]:
        """Get the final URL from Google News redirect"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            session = requests.Session()

            resp = session.get(
                google_url,
                headers=headers,
                timeout=15,
                allow_redirects=True,
                stream=True,
            )

            final_url = resp.url

            if "news.google.com" in final_url:
                return None

            return final_url
        except Exception as e:
            return None

            return current_url
        except Exception as e:
            return None

    def _extract_article_content(self, url: str, source: str) -> str:
        """Extract article content from source URL"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
            }

            final_url = self._get_final_url(url)
            if not final_url:
                return ""

            resp = requests.get(final_url, headers=headers, timeout=15)
            if resp.status_code != 200:
                return ""

            html_text = resp.text

            content = ""

            url_lower = final_url.lower()

            if "investor.id" in url_lower:
                patterns = [
                    r'<div[^>]*class="article-body[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                    r"<article[^>]*>(.*?)</article>",
                    r'<div[^>]*id="article-content"[^>]*>(.*?)</div>',
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            elif "kontan.co.id" in url_lower:
                patterns = [
                    r'<div[^>]*class="article__body[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                    r"<article[^>]*>(.*?)</article>",
                    r'<div[^>]*class="read[^"]*"[^>]*>(.*?)</div>',
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            elif "cnbcindonesia.com" in url_lower:
                patterns = [
                    r'<div[^>]*class="article__body[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                    r"<article[^>]*>(.*?)</article>",
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            elif "bloombergtechnoz" in url_lower or "bt.hero.id" in url_lower:
                patterns = [
                    r'<div[^>]*class="article-content[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                    r"<article[^>]*>(.*?)</article>",
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            elif "kabarbursa" in url_lower:
                patterns = [
                    r'<div[^>]*class="article-body[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                    r"<article[^>]*>(.*?)</article>",
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            elif "bisnis.com" in url_lower:
                patterns = [
                    r'<div[^>]*class="article-content[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="content[^"]*"[^>]*>(.*?)</div>',
                ]
                for pattern in patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 50:
                            break

            else:
                common_patterns = [
                    r'<div[^>]*class="[^"]*article[^"]*"[^>]*>(.*?)</div>',
                    r'<div[^>]*class="[^"]*content[^"]*"[^>]*>(.*?)</div>',
                    r"<main[^>]*>(.*?)</main>",
                    r"<article[^>]*>(.*?)</article>",
                ]
                for pattern in common_patterns:
                    match = re.search(pattern, html_text, re.DOTALL | re.IGNORECASE)
                    if match:
                        content = self._clean_html(match.group(1))
                        if len(content) > 100:
                            break

            if content and len(content) > 50:
                return content[:1000]

        except Exception as e:
            pass
        return ""

    def _clean_html(self, html_text: str) -> str:
        """Clean HTML and extract text"""
        text = re.sub(
            r"<script[^>]*>.*?</script>", "", html_text, flags=re.DOTALL | re.IGNORECASE
        )
        text = re.sub(
            r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE
        )
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        text = html.unescape(text)
        text = text.strip()
        return text

    def _build_query(self, ticker: str) -> str:
        """Build search query for ticker"""
        ticker_code = ticker.replace(".JK", "").upper()

        queries = [
            f'"{ticker_code} saham"',
            f'"{ticker_code}" OR "{ticker_code}.JK"',
            f"{ticker_code} saham Indonesia",
        ]

        return queries[0]

    def get_news_for_ticker(
        self,
        ticker: str,
        max_news: int = 5,
        use_cache: bool = True,
        fetch_content: bool = True,
    ) -> List[Dict]:
        """Get news related to a specific stock ticker

        Args:
            ticker: Stock ticker (e.g., "BBCA.JK")
            max_news: Maximum number of news to return
            use_cache: Whether to use cached results
            fetch_content: Whether to fetch full article content

        Returns:
            List of news dicts with title, link, source, date, content
        """
        ticker_code = ticker.replace(".JK", "").upper()

        cache_key = f"{ticker_code}_{fetch_content}"
        if use_cache and cache_key in self.cache:
            cached_news, cached_time = self.cache[cache_key]
            if datetime.now().timestamp() - cached_time < self.cache_duration:
                return cached_news[:max_news]

        news = self._fetch_google_news(ticker_code)

        if news and fetch_content:
            news = self._fetch_article_contents(news)

        if news:
            self.cache[cache_key] = (news, datetime.now().timestamp())

        return news[:max_news]

    def _fetch_article_contents(self, news: List[Dict]) -> List[Dict]:
        """Fetch full article content for news items"""
        for item in news[:3]:
            if not item.get("content"):
                content = self._extract_article_content(
                    item.get("link", ""), item.get("source", "")
                )
                item["content"] = content
        return news

    def _fetch_google_news(self, ticker_code: str) -> List[Dict]:
        """Fetch news from Google News RSS"""
        query = f'"{ticker_code}" saham OR "{ticker_code}" bursa OR "{ticker_code}" IDX'

        params = {
            "q": query,
            "hl": "id",
            "gl": "ID",
            "ceid": "ID:id",
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        try:
            response = requests.get(
                self.GOOGLE_NEWS_RSS, params=params, headers=headers, timeout=15
            )

            if response.status_code != 200:
                return []

            return self._parse_rss(response.text, ticker_code)

        except Exception as e:
            self.console.print(f"[dim]News fetch error: {e}[/dim]")
            return []

    def _parse_rss(self, rss_text: str, ticker_code: str) -> List[Dict]:
        """Parse RSS XML response"""
        news_list = []

        try:
            root = ET.fromstring(rss_text)

            for item in root.findall(".//item")[:10]:
                title_elem = item.find("title")
                link_elem = item.find("link")
                pub_date_elem = item.find("pubDate")
                source_elem = item.find("source")
                desc_elem = item.find("description")

                if title_elem is None:
                    continue

                title = title_elem.text or ""

                if not self._is_relevant(title, ticker_code):
                    continue

                link = link_elem.text if link_elem is not None else ""
                pub_date = pub_date_elem.text if pub_date_elem is not None else ""
                source = source_elem.text if source_elem is not None else "Google News"

                description = ""
                if desc_elem is not None and desc_elem.text:
                    import re

                    desc_text = desc_elem.text
                    desc_text = re.sub(r"<[^>]+>", "", desc_text)
                    desc_text = desc_text.strip()
                    if len(desc_text) > 10:
                        description = desc_text

                relative_date, absolute_date = self._format_date(pub_date or "")

                news_list.append(
                    {
                        "title": title,
                        "description": description,
                        "link": link,
                        "source": source,
                        "date": relative_date,
                        "date_full": absolute_date,
                    }
                )

        except ET.ParseError:
            pass

        return news_list

    def _is_relevant(self, title: str, ticker_code: str) -> bool:
        """Check if news is relevant to the ticker"""
        title_lower = title.lower()
        ticker_lower = ticker_code.lower()

        if ticker_lower in title_lower:
            return True

        keywords = [
            ticker_lower,
            "saham",
            "bursa",
            "idx",
            "emiten",
            "saham",
            "stock",
        ]

        if ticker_lower in title_lower:
            return True

        return ticker_lower in title_lower

    def _format_date(self, pub_date: Optional[str]) -> tuple:
        """Format publication date - returns (relative, absolute)"""
        if not pub_date:
            return ("", "")

        try:
            dt = datetime.strptime(pub_date, "%a, %d %b %Y %H:%M:%S %Z")

            now = datetime.now()
            diff = now - dt.replace(tzinfo=None)

            absolute = dt.strftime("%d %b %Y")

            if diff.days == 0:
                hours = diff.seconds // 3600
                if hours == 0:
                    minutes = diff.seconds // 60
                    return (f"{minutes} menit lalu", absolute)
                return (f"{hours} jam lalu", absolute)
            elif diff.days == 1:
                return ("Kemarin", absolute)
            elif diff.days < 7:
                return (f"{diff.days} hari lalu", absolute)
            else:
                return (absolute, absolute)

        except:
            return (pub_date, pub_date)

    def get_market_news(self, max_news: int = 5) -> List[Dict]:
        """Get general Indonesian stock market news"""
        query = "IHSG OR bursa saham Indonesia OR IDX"

        params = {
            "q": query,
            "hl": "id",
            "gl": "ID",
            "ceid": "ID:id",
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        try:
            response = requests.get(
                self.GOOGLE_NEWS_RSS, params=params, headers=headers, timeout=15
            )

            if response.status_code != 200:
                return []

            return self._parse_market_news(response.text)[:max_news]

        except:
            return []

    def _parse_market_news(self, rss_text: str) -> List[Dict]:
        """Parse market news RSS"""
        news_list = []

        try:
            root = ET.fromstring(rss_text)

            for item in root.findall(".//item")[:10]:
                title_elem = item.find("title")
                link_elem = item.find("link")
                pub_date_elem = item.find("pubDate")
                source_elem = item.find("source")

                if title_elem is None:
                    continue

                title = title_elem.text or ""
                link = link_elem.text if link_elem is not None else ""
                pub_date = pub_date_elem.text if pub_date_elem is not None else ""
                source = source_elem.text if source_elem is not None else "Google News"

                relative_date, absolute_date = self._format_date(pub_date or "")

                news_list.append(
                    {
                        "title": title,
                        "link": link,
                        "source": source,
                        "date": relative_date,
                        "date_full": absolute_date,
                    }
                )

        except:
            pass

        return news_list

    def format_news_for_prompt(self, news_list: List[Dict], max_news: int = 3) -> str:
        """Format news for AI prompt"""
        if not news_list:
            return "Tidak ada berita terkait ditemukan."

        lines = ["=== BERITA TERKAIT ==="]

        for i, news in enumerate(news_list[:max_news], 1):
            date_info = f"{news['date']} ({news.get('date_full', news['date'])})"
            lines.append(f"\n{i}. {news['title']}")
            lines.append(f"   Sumber: {news['source']} | {date_info}")
            if news.get("content"):
                lines.append(f"   Isi berita: {news['content'][:500]}...")
            else:
                lines.append(f"   Catatan: Hanya judul yang tersedia")

        return "\n".join(lines)

    def format_news_for_display(self, news_list: List[Dict], max_news: int = 5) -> str:
        """Format news for console display"""
        if not news_list:
            return "[dim]Tidak ada berita terkait[/dim]"

        lines = []

        for i, news in enumerate(news_list[:max_news], 1):
            date_info = f"{news['date']} ({news.get('date_full', news['date'])})"
            lines.append(f"\n[bold cyan]{i}.[/bold cyan] {news['title']}")
            lines.append(f"   [dim]{news['source']} | {date_info}[/dim]")

        return "\n".join(lines)

    def format_news_for_display(self, news_list: List[Dict], max_news: int = 5) -> str:
        """Format news for console display"""
        if not news_list:
            return "[dim]Tidak ada berita terkait[/dim]"

        lines = []

        for i, news in enumerate(news_list[:max_news], 1):
            lines.append(f"\n[bold cyan]{i}.[/bold cyan] {news['title']}")
            lines.append(f"   [dim]{news['source']} | {news['date']}[/dim]")

        return "\n".join(lines)


def get_stock_news(ticker: str, max_news: int = 5) -> List[Dict]:
    """Convenience function to get news for a ticker"""
    scraper = NewsScraper()
    return scraper.get_news_for_ticker(ticker, max_news)
