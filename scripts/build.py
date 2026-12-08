"""Collect public technology feeds and build the independent NewAI website."""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.news_sources import (
    CATEGORIES, SOURCES, SOURCE_MAP, PublicHTML, article_time, categorize,
    collect_sources, excerpt, fetch_bytes, merge_articles, parse_date, safe_url,
    select_current, utc_now,
)

URL = 'https://newai.vc.ci'
TITLE = 'NewAI'
CST = timezone(timedelta(hours=8))
PUBLIC = ROOT / 'public'


def esc(value):
    return html.escape(str(value or ''), quote=True)


def icon(name):
    return f'<svg class="icon" width="20" height="20" aria-hidden="true"><use href="/assets/icons.svg#{name}"></use></svg>'


def link(item):
    return '/stories/' + item['slug'] + '/'


def date(value, short=True):
    parsed = parse_date(value)
    return parsed.astimezone(CST).strftime('%m-%d %H:%M' if short else '%Y-%m-%d %H:%M') if parsed else '时间未提供'


def picture(item, eager=False, large=False):
    if not item.get('image'):
        return ''
    size = 'calc(100vw - 40px)' if large else '(max-width: 600px) 96px, 150px'
    variants = item.get('image_variants') or []
    srcset = ', '.join(f'{row["src"]} {row["width"]}w' for row in variants)
    extra = f' srcset="{esc(srcset)}" sizes="{size}"' if srcset else ''
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img src="{esc(item["image"])}"{extra} width="960" height="600" alt="" {loading}>'


def meta(item):
    label = CATEGORIES[item['category']][0]
    value = item.get('published_at') or item['first_seen']
    return f'<div class="story-meta"><a class="category-tag" href="/?category={esc(item["category"])}">{label}</a><span>{esc(item["source"])}</span><time datetime="{esc(value)}">{date(value)}</time>{"<span class=language>EN</span>" if item.get("lang") == "en" else ""}</div>'


def bookmark(item):
    return f'<button class="icon-button save" type="button" data-save="{esc(item["slug"])}" title="稍后读" aria-label="收藏资讯" aria-pressed="false">{icon("bookmark")}</button>'


def card(item):
    visual = f'<a class="row-image" href="{link(item)}" tabindex="-1" aria-hidden="true">{picture(item)}</a>' if item.get('image') else ''
    summary = f'<p class="row-summary">{esc(item["summary"])}</p>' if item.get('summary') else ''
    return f'<article class="news-row" data-slug="{esc(item["slug"])}"><div class="row-body">{meta(item)}<h3><a href="{link(item)}" {"lang=en" if item.get("lang") == "en" else ""}>{esc(item["title"])}</a></h3>{summary}<div class="row-bottom"><a class="read-more" href="{link(item)}">查看摘要 {icon("arrow-up-right")}</a>{bookmark(item)}</div></div>{visual}</article>'


def document(title, content, route='/', description='', item=None):
    description = description or 'NewAI，追踪汽车、数码、人工智能与前沿科技的每日进展。'
    css = hashlib.sha256((PUBLIC / 'assets' / 'app.css').read_bytes()).hexdigest()[:10]
    js = hashlib.sha256((PUBLIC / 'assets' / 'app.js').read_bytes()).hexdigest()[:10]
    built = json.loads((ROOT / 'data' / 'catalog.json').read_text(encoding='utf-8'))['built_at']
    day = parse_date(built).astimezone(CST)
    og_image = f'<meta property="og:image" content="{URL}{esc(item["image"])}">' if item and item.get('image') else ''
    metadata = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': TITLE, 'url': URL}
    if item:
        metadata = {'@context': 'https://schema.org', '@type': 'NewsArticle', 'headline': item['title'], 'url': URL + route, 'isBasedOn': item['url'], 'publisher': {'@type': 'Organization', 'name': TITLE}}
        if item.get('published_at'):
            metadata['datePublished'] = item['published_at']
    structured = json.dumps(metadata, ensure_ascii=False).replace('<', '\u003c')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>{esc(title)} · NewAI</title><meta name="description" content="{esc(description)}"><link rel="canonical" href="{URL}{route}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:type" content="{"article" if item else "website"}"><meta property="og:url" content="{URL}{route}">{og_image}<link rel="icon" href="/assets/favicon.svg"><link rel="stylesheet" href="/assets/app.css?v={css}"><script src="/assets/app.js?v={js}" defer></script><link rel="alternate" type="application/rss+xml" title="NewAI RSS" href="/rss.xml"><script type="application/ld+json">{structured}</script></head>
<body><a class="skip-link" href="#main">跳到正文</a><header class="site-header"><div class="topline shell"><a class="wordmark" href="/">NEW<span>AI</span><span class="brand-dot" aria-hidden="true"></span></a><span class="brand-note">科技，在此刻发生。</span><div class="header-actions"><a class="header-link" href="/sources/">资讯来源</a><a class="icon-button" href="/rss.xml" title="RSS 订阅" aria-label="RSS 订阅">{icon('rss')}</a><button class="icon-button" type="button" id="theme" title="切换主题" aria-label="切换主题">{icon('sun-moon')}</button></div></div><nav class="main-nav shell" aria-label="主导航"><a href="/" class="nav-home">最新</a><a href="/?category=automotive">汽车</a><a href="/?category=digital">数码</a><a href="/?category=research">大模型</a><a href="/?category=products">AI 产品</a><a href="/?category=developers">开发</a><a href="/?category=hardware">硬件</a><a href="/?category=technology">科技前沿</a><a href="/?category=industry">产业</a><a href="/?saved=1" class="saved-nav">{icon('bookmark')}稍后读<span id="saved-badge" hidden></span></a></nav></header>
{content}<footer class="site-footer shell"><a class="wordmark" href="/">NEW<span>AI</span></a><p>汽车 · 数码 · 人工智能 · 前沿科技</p><div><a href="/sources/">来源与内容准则</a><a href="/rss.xml">RSS 订阅</a><span>© {day.year} NewAI</span></div></footer><div class="toast" id="toast" role="status" aria-live="polite" hidden></div></body></html>'''


def write(route, text):
    target = PUBLIC / route.lstrip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def choose_features(items):
    chinese = [item for item in items if item.get('lang') == 'zh']
    lead = next((item for item in chinese if item.get('image') and item.get('summary')), None) or next((item for item in items if item.get('image')), items[0])
    selected = [lead]
    seen = {lead['category']}
    for item in chinese + items:
        if item not in selected and item['category'] not in seen:
            selected.append(item)
            seen.add(item['category'])
        if len(selected) == 4:
            break
    return selected


def render_home(items, catalog):
    selected = choose_features(items)
    lead = selected[0]
    others = ''.join(f'<article class="feature-small">{meta(item)}<h2><a href="{link(item)}">{esc(item["title"])}</a></h2><p>{esc(item.get("summary"))}</p></article>' for item in selected[1:])
    feature = f'<section class="featured" id="featured" aria-label="今日精选"><article class="feature-lead"><a class="lead-image" href="{link(lead)}" tabindex="-1" aria-hidden="true">{picture(lead, eager=True, large=True)}</a><div>{meta(lead)}<h2><a href="{link(lead)}">{esc(lead["title"])}</a></h2><p>{esc(lead.get("summary"))}</p></div></article><div class="feature-others">{others}</div></section>'
    tabs = '<a class="filter active" href="/" data-category="all" aria-current="true">全部</a>' + ''.join(f'<a class="filter" href="/?category={key}" data-category="{key}">{value[0].replace("与消费", "").replace("与出行", "").replace("大模型与研究", "大模型")}</a>' for key, value in CATEGORIES.items())
    recent = [item for item in items if item not in selected]
    topics = ''.join(f'<a href="/?category={key}"><span>{value[0]}</span><strong>{sum(row["category"] == key for row in items):02d}</strong>{icon("arrow-up-right")}</a>' for key, value in CATEGORIES.items())
    source_count = sum(row['ok'] for row in catalog['sources'])
    content = f'''<main class="shell" id="main"><div class="edition-bar"><h1><span class="live-dot" aria-hidden="true"></span>今日科技</h1><span>{date(catalog['built_at'], False)} 更新 <span class="edition-sep">/</span> {source_count} 个来源</span></div>{feature}
<div class="feed-layout"><section class="feed" aria-label="资讯列表"><div class="feed-heading"><h2 id="feed-title">最新动态<span class="accent">.</span></h2><span id="result-count" aria-live="polite">{len(recent)} 条资讯</span></div><form class="search" id="search" role="search" action="/">{icon('search')}<label class="sr-only" for="query">搜索资讯</label><input type="search" id="query" name="q" placeholder="搜索汽车、产品、公司或关键词" maxlength="120"><button class="icon-button" type="submit" title="搜索" aria-label="搜索">{icon('arrow-right')}</button></form><nav class="filters" aria-label="资讯分类">{tabs}</nav><div class="feed-controls"><label><span class="sr-only">资讯语言</span><select id="language"><option value="all">全部语言</option><option value="zh">中文</option><option value="en">English</option></select></label><label><span class="sr-only">资讯排序</span><select id="sort"><option value="newest">最新发布</option><option value="oldest">最早发布</option></select></label><button class="clear text-button" id="clear" type="button" hidden>清除筛选{icon('x')}</button></div><div id="feed-list">{''.join(card(item) for item in recent[:18])}</div><div class="empty" id="empty" hidden>{icon('search')}<h3>暂时没有相关资讯</h3><p>试试其他关键词或分类。</p><button class="button" id="reset" type="button">查看全部</button></div><button type="button" class="load-more" id="more" hidden>加载更多{icon('plus')}</button><p class="feed-error" id="feed-error" hidden role="status">资讯索引暂时无法读取。<button type="button" class="text-button" id="retry">重新加载</button></p></section>
<aside class="sidebar"><section><div class="aside-heading"><span class="live-dot"></span><h2>正在追踪</h2></div><div class="topic-list">{topics}</div></section><section class="subscribe"><span class="eyebrow">DAILY SIGNALS</span><h2>让值得关注的，<br>留在你的阅读里。</h2><p>订阅 NewAI 的最新科技进展。</p><a class="button" href="/rss.xml">{icon('rss')}订阅 RSS</a><button class="text-button" type="button" data-copy="{URL}/rss.xml">{icon('copy')}复制订阅地址</button></section><section class="source-note"><span class="eyebrow">FROM THE SOURCE</span><h2>每条消息，都有来处。</h2><p>来自技术团队、专业媒体与研究机构的公开发布。</p><a class="text-link" href="/sources/">查看全部来源{icon('arrow-up-right')}</a></section></aside></div></main>'''
    content = content.replace('<div id="feed-list">', f'<div id="feed-list" data-featured="{esc(json.dumps([row["slug"] for row in selected]))}">')
    write('/', document('汽车、数码与 AI 科技资讯', content))


def render_article(item, items):
    summary = esc(item.get('summary')) or '该公开订阅源未提供摘要，请前往来源阅读完整内容。'
    image = f'<figure class="article-image">{picture(item, eager=True, large=True)}<figcaption>图片来自 {esc(item["source"])} 的公开发布。</figcaption></figure>' if item.get('image') else ''
    related = [row for row in items if row['category'] == item['category'] and row['slug'] != item['slug']][:3]
    content = f'''<main class="shell article-page" id="main"><nav class="breadcrumbs" aria-label="面包屑"><a href="/">最新资讯</a>{icon('chevron-right')}<a href="/?category={item['category']}">{CATEGORIES[item['category']][0]}</a></nav><article class="article"><header>{meta(item)}<h1>{esc(item['title'])}</h1><div class="article-actions"><a class="button original-link" href="{esc(item['url'])}" target="_blank" rel="noopener noreferrer">前往 {esc(item['source'])} 阅读原文{icon('arrow-up-right')}</a><div>{bookmark(item)}<button class="icon-button" type="button" id="share" title="分享资讯" aria-label="分享资讯">{icon('share-2')}</button><button class="icon-button" type="button" title="复制链接" aria-label="复制链接" data-copy="{URL}{link(item)}">{icon('link')}</button></div></div></header>{image}<section class="summary"><span class="eyebrow">AT A GLANCE</span><h2>来源摘要</h2><p {"lang=en" if item.get('lang') == 'en' else ''}>{summary}</p></section><dl class="article-facts"><div><dt>资讯来源</dt><dd>{esc(item['source'])}</dd></div><div><dt>{'原始发布时间' if item.get('published_at') else '本站收录时间'}</dt><dd>{date(item.get('published_at') or item['first_seen'], False)}（北京时间）</dd></div><div><dt>原文语言</dt><dd>{'英语' if item.get('lang') == 'en' else '中文'}</dd></div></dl><p class="attribution">本站提供原文标题与公开摘要索引。完整报道、图片版权和后续更正归原发布方。</p></article><section class="related"><h2>继续关注<span class="accent">.</span></h2>{''.join(card(row) for row in related)}</section></main>'''
    write(link(item), document(item['title'], content, link(item), item.get('summary') or item['title'], item))


def render_sources(catalog):
    statuses = {row['id']: row for row in catalog['sources']}
    cards = []
    for source in SOURCES:
        status = statuses.get(source['id'], {})
        state = '采集成功' if status.get('ok') else '暂时不可用'
        cards.append(f'<article class="source-card"><div><span class="eyebrow">{"中文" if source["lang"] == "zh" else "ENGLISH"}</span><span class="source-status {"ok" if status.get("ok") else "unavailable"}">{state}</span></div><h2><a href="{esc(source["url"])}" target="_blank" rel="noopener noreferrer">{esc(source["name"])}{icon("arrow-up-right")}</a></h2><p>{esc(source["description"])}</p><span class="source-checked">{date(status.get("checked_at"))} 检查</span></article>')
    content = f'<main class="shell sources-page" id="main"><header class="page-heading"><span class="eyebrow">FROM THE SOURCE</span><h1>资讯来源<span class="accent">.</span></h1><p>每条消息都有来处，每个进展都值得回到原文核对。</p></header><div class="source-grid">{"".join(cards)}</div><section class="editorial"><h2>内容准则</h2><p>NewAI 收集汽车、数码、AI、开发、硬件与科学领域的公开 RSS / Atom。标题、摘要与发布时间来自原发布方，社区讨论单独保留其来源。链接去重后按主题分类；来源异常时保留已有内容。</p><p>完整报道与图片版权归原发布方。RSS 保留原始时间与稳定条目标识，不将旧消息重新标记为新发布。页面时间统一为北京时间。</p><p>资讯计划每六小时刷新一次，最近更新于 {date(catalog["built_at"], False)}。定时任务可能受平台排队或来源可用性影响。</p></section></main>'
    write('/sources/', document('资讯来源与内容准则', content, '/sources/'))


def enrich(root, items):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 40_000_000
    target = root / 'images'
    target.mkdir(parents=True, exist_ok=True)
    candidates = [item for item in items[:40] if not item.get('image')]

    def one(item):
        try:
            image_url = item.get('image_url', '')
            if not image_url or not item.get('summary'):
                raw, _ = fetch_bytes(item['url'], limit=3_000_000, timeout=8)
                page = PublicHTML()
                page.feed(raw.decode('utf-8', errors='replace'))
                image_url = image_url or safe_url(page.meta.get('og:image') or page.meta.get('twitter:image'), item['url'])
                if not item.get('summary') and item['source_id'] != 'hackernews':
                    item['summary'] = excerpt(page.meta.get('description') or page.meta.get('og:description'), 160)
            if not image_url:
                return
            raw, _ = fetch_bytes(image_url, limit=5_000_000, timeout=10)
            digest = hashlib.sha256(image_url.encode()).hexdigest()[:20]
            variants = []
            with Image.open(io.BytesIO(raw)) as image:
                if image.width < 300 or image.height < 150:
                    return
                image = ImageOps.exif_transpose(image).convert('RGB')
                image.thumbnail((960, 600), Image.Resampling.LANCZOS)
                widths = sorted({min(320, image.width), min(640, image.width), image.width})
                for width in widths:
                    filename = f'{digest}-{width}.webp'
                    resized = image.resize((width, max(1, round(image.height * width / image.width))), Image.Resampling.LANCZOS)
                    resized.save(target / filename, 'WEBP', quality=77, method=5)
                    variants.append({'src': '/assets/images/' + filename, 'width': width})
            item['image'] = variants[-1]['src']
            item['image_variants'] = variants
        except Exception as error:
            print(f'image skipped: {item["source_id"]}: {type(error).__name__}', file=sys.stderr)

    with ThreadPoolExecutor(max_workers=6) as executor:
        list(executor.map(one, candidates))


def build(cached=False):
    stored = ROOT / 'data' / 'catalog.json'
    previous = json.loads(stored.read_text(encoding='utf-8')) if stored.exists() else {}
    if cached:
        if not previous:
            raise SystemExit('No stored edition is available')
        catalog = previous
    else:
        incoming, statuses = collect_sources(previous.get('sources'))
        if sum(bool(row['ok']) for row in statuses) < 2:
            raise SystemExit('Fewer than two sources succeeded; the published edition was preserved')
        articles = merge_articles(incoming, previous.get('articles', []))
        for item in articles:
            source = SOURCE_MAP.get(item['source_id'], {})
            item['category'] = categorize(item['title'], source.get('category', 'technology'))
        enrich(ROOT / 'static', select_current(articles))
        catalog = {'built_at': utc_now().isoformat(), 'articles': articles, 'sources': statuses}
        stored.parent.mkdir(parents=True, exist_ok=True)
        stored.write_text(json.dumps(catalog, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    items = select_current(catalog['articles'])
    if not items:
        raise SystemExit('No current stories; the published edition was preserved')
    PUBLIC.mkdir(exist_ok=True)
    shutil.copytree(ROOT / 'static', PUBLIC / 'assets', dirs_exist_ok=True)
    render_home(items, catalog)
    render_sources(catalog)
    for item in catalog['articles']:
        render_article(item, items)
    (PUBLIC / 'data').mkdir(exist_ok=True)
    keys = ('slug', 'title', 'summary', 'source', 'source_id', 'lang', 'category', 'published_at', 'first_seen', 'image', 'image_variants')
    (PUBLIC / 'data' / 'news.json').write_text(json.dumps([{key: row.get(key) for key in keys} for row in catalog['articles']], ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (PUBLIC / 'data' / 'edition.json').write_text(json.dumps({'built_at': catalog['built_at'], 'count': len(items), 'sources': sum(row['ok'] for row in catalog['sources']), 'domain': URL}), encoding='utf-8')
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    for key, value in [('title', TITLE), ('link', URL), ('description', '汽车、数码、AI 与前沿科技。'), ('language', 'zh-CN'), ('lastBuildDate', format_datetime(parse_date(catalog['built_at'])))]:
        ET.SubElement(channel, key).text = value
    for item in items:
        row = ET.SubElement(channel, 'item')
        for key, value in [('title', item['title']), ('link', URL + link(item)), ('guid', URL + link(item)), ('pubDate', format_datetime(article_time(item))), ('description', item.get('summary') or item['title']), ('category', CATEGORIES[item['category']][0])]:
            ET.SubElement(row, key).text = value
        ET.SubElement(row, 'source', url=SOURCE_MAP[item['source_id']]['feed']).text = item['source']
    (PUBLIC / 'rss.xml').write_bytes(ET.tostring(rss, encoding='utf-8', xml_declaration=True))
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in ['/', '/sources/'] + [link(row) for row in catalog['articles']]:
        ET.SubElement(ET.SubElement(sitemap, 'url'), 'loc').text = URL + route
    (PUBLIC / 'sitemap.xml').write_bytes(ET.tostring(sitemap, encoding='utf-8', xml_declaration=True))
    (PUBLIC / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n', encoding='utf-8')
    (PUBLIC / '404.html').write_text(document('页面未找到', '<main class="shell empty" id="main"><h1>这一页暂时不在这里。</h1><a class="button" href="/">浏览最新资讯</a></main>', '/404.html'), encoding='utf-8')
    (PUBLIC / '_headers').write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'\n/assets/images/*\n  Cache-Control: public, max-age=31536000, immutable\n", encoding='utf-8')
    assert (PUBLIC / 'index.html').exists()
    assert all((PUBLIC / link(row).lstrip('/') / 'index.html').exists() for row in catalog['articles'])
    print(json.dumps({'stories': len(items), 'archive': len(catalog['articles']), 'sources': sum(row['ok'] for row in catalog['sources']), 'images': sum(bool(row.get('image')) for row in items)}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cached', action='store_true')
    build(parser.parse_args().cached)
