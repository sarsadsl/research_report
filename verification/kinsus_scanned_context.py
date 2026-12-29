"""Pinned public Kinsus issuer image-only statement pages, independently reproducible OCR.

No provider/model call and no brokerage evidence. The original PDF bytes remain the
source identity. Numeric rows must agree at two independent raster resolutions.
The separately labeled visual header transcription is not OCR output.
"""
from __future__ import annotations
import hashlib,os,re
from pathlib import Path
from functools import lru_cache

SOURCE_ID='kinsus-3189-official-2026q3'
RAW_SHA256='9f7e4bd8f13791388bfc2b998ddd4a4634288d3f7681b6fa14901087a40181ec'
OCR_ASSETS={'eng':'7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2','chi_tra':'529c5b5797d64b126065cd55f2bb4c7fd7b15790798091b1ff259941a829330b'}
REQUIRED_PAGES=(3,4,9)
OCF_VALUES=(7446436,4434252)
# These public issuer statement header characters are separately visually checked
# against the exact pinned original page, not substituted for OCR text.
VISUAL_HEADER_9='原圖視覺辨識（非原生文字／非OCR改寫）：民國一一五年及一一四年前三季（一月一日至九月三十日），合併現金流量表，金額以新台幣仟元為單位。'
VISUAL_REVIEW_3='原圖視覺辨識（非原生文字／非OCR改寫）：無保留結論；核閱範圍小於查核，無法表示查核意見。'
sha=lambda data:hashlib.sha256(data).hexdigest()
compact=lambda text:re.sub(r'\s+','',text)

def require(ok,code):
    if not ok:raise ValueError(code)

def _assets(tessdata):
    if tessdata is None:
        # Existing local official-source OCR assets. Explicit override supports
        # another approved environment without embedding any user-specific path.
        path=os.environ.get('RESEARCH_OFFICIAL_OCR_TESSDATA') or os.environ.get('TESSDATA_PREFIX')
        if path is None and os.environ.get('LOCALAPPDATA'):path=str(Path(os.environ['LOCALAPPDATA'])/'ResearchReportAutomation'/'tessdata')
        tessdata=path
    require(bool(tessdata),'KINSUS_SCAN_OCR_ASSET_REQUIRED')
    root=Path(tessdata).resolve()
    for name,digest in OCR_ASSETS.items():
        p=root/(name+'.traineddata')
        require(p.is_file() and sha(p.read_bytes())==digest,'KINSUS_SCAN_OCR_ASSET_HASH')
    return str(root)

def _physical_lines(words):
    grouped=[]
    for word in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
        y=(word[1]+word[3])/2
        if not grouped or abs(grouped[-1][0]-y)>2.5:grouped.append([y,[]])
        grouped[-1][1].append(word)
    return [' '.join(w[4] for w in sorted(row,key=lambda w:w[0])) for _,row in grouped]

def _ocr_pix(pix,dpi,tessdata,language='eng+chi_tra'):
    import pymupdf
    raw=pix.tobytes('png')
    with pymupdf.open() as flat:
        p=flat.new_page(width=pix.width*72/dpi,height=pix.height*72/dpi);p.insert_image(p.rect,stream=raw)
        tp=p.get_textpage_ocr(language=language,dpi=dpi,full=True,tessdata=tessdata)
        words=p.get_text('words',textpage=tp,sort=True)
    return _physical_lines(words),sha(raw)

def _crop_pix(pix,box):
    import pymupdf
    x0,y0,x1,y1=box
    require(pix.n==3 and 0<=x0<x1<=pix.width and 0<=y0<y1<=pix.height,'KINSUS_SCAN_CROP_INVALID')
    src=pix.samples;stride=pix.width*3
    cropped=b''.join(src[y*stride+x0*3:y*stride+x1*3] for y in range(y0,y1))
    return pymupdf.Pixmap(pymupdf.csRGB,x1-x0,y1-y0,cropped,False)

def validate_scanned_projection(rows,year_lines):
    """Reject wrong money, review status, or missing separately cropped year headers."""
    require(set(rows)=={(p,d) for p in REQUIRED_PAGES for d in (300,400)},'KINSUS_SCAN_PAGE_COVERAGE')
    for dpi in (300,400):
        # In both independently rendered raster OCR passes the same actual result.
        audit=compact(' '.join(rows[(3,dpi)]))
        require(all(x in audit for x in ('無保留結論','小於查核工作之範圍','無法表示查核意見')),'KINSUS_SCAN_REVIEW_SCOPE')
        date=compact(' '.join(rows[(4,dpi)]))
        require('一一五年十月三十日' in date,'KINSUS_SCAN_REVIEW_DATE')
        matches=[]
        for line in rows[(9,dpi)]:
            if '營業活動之淨現金流入(出)' in compact(line):
                values=re.findall(r'\(?-?\d{1,3}(?:,\d{3})+\)?',line)
                matches.append(values)
        require(matches==[[f'{OCF_VALUES[0]:,}',f'{OCF_VALUES[1]:,}']],'KINSUS_SCAN_OCF_DUAL_AGREEMENT')
    require(len(year_lines)==2 and '一一五年' in compact(' '.join(year_lines[0])) and '一一四年' in compact(' '.join(year_lines[1])),'KINSUS_SCAN_PERIOD_HEADER')
    require('前三' in compact(' '.join(year_lines[0])) and '前三' in compact(' '.join(year_lines[1])),'KINSUS_SCAN_PERIOD_QUARTERS')
    return True

@lru_cache(maxsize=1)
def _extract(raw,tessdata):
    import pymupdf
    require(sha(raw)==RAW_SHA256,'KINSUS_SCAN_RAW_HASH')
    rows={};images={};year_lines=[];header_images=[]
    with pymupdf.open(stream=raw,filetype='pdf') as doc:
        require(len(doc)>=9,'KINSUS_SCAN_PAGE_COVERAGE')
        for n in REQUIRED_PAGES:
            page=doc[n-1]
            require(not page.get_text().strip(),'KINSUS_SCAN_NOT_IMAGE_ONLY')
            for dpi in (300,400):
                pix=page.get_pixmap(dpi=dpi,alpha=False);lines,img_sha=_ocr_pix(pix,dpi,tessdata);rows[(n,dpi)]=lines;images[(n,dpi)]=img_sha
                if n==9 and dpi==400:
                    for x0,x1 in ((.824,.890),(.898,.965)):
                        box=(int(pix.width*x0),int(pix.height*.13),int(pix.width*x1),int(pix.height*.166))
                        crop=_crop_pix(pix,box);yl,yh=_ocr_pix(crop,dpi,tessdata,'chi_tra');year_lines.append(yl);header_images.append({'bboxPixels':box,'sha256':yh})
    validate_scanned_projection(rows,year_lines)
    # Page 9 cropped OCR lines are separate region evidence (not replacing or
    # correcting any native text). Page 3/4 use their actual full-page OCR.
    out={n:tuple(rows[(n,400)]) for n in REQUIRED_PAGES}
    out[9]=tuple(['原圖欄位裁區 OCR（民國期別）：',*year_lines[0],*year_lines[1],*out[9]])
    proof={'sourceId':SOURCE_ID,'rawSha256':RAW_SHA256,'nativeTextEmptyPages':list(REQUIRED_PAGES),'ocrAssetHashes':OCR_ASSETS,'ocrEngine':pymupdf.VersionBind,'pageImages':{f'{p}:{d}':v for (p,d),v in images.items()},'croppedYearImages':header_images,'visualHeader':VISUAL_HEADER_9,'visualReview':VISUAL_REVIEW_3,'dualDpiRows':{f'{p}:{d}':rows[(p,d)] for p,d in rows},'yearCropOCR':year_lines}
    return out,proof

def scanned_pages(raw,tessdata=None):
    """Exact issuer source only. Nonmatching raw bytes may never use this projection."""
    require(sha(raw)==RAW_SHA256,'KINSUS_SCAN_RAW_HASH')
    return _extract(raw,_assets(tessdata))

def scanned_excerpt(raw,tessdata=None):
    pages,proof=scanned_pages(raw,tessdata)
    # Every paragraph clearly distinguishes raw page OCR and visual checking.
    result={}
    for page,lines in pages.items():
        visual=VISUAL_REVIEW_3 if page==3 else VISUAL_HEADER_9 if page==9 else ''
        evidence_hash=sha('\n'.join(lines).encode())
        result[page]='掃描原件頁級OCR（非原生文字；雙DPI及來源SHA核對）；raw SHA256='+RAW_SHA256+'；OCR lines SHA256='+evidence_hash+'\n'+'\n'.join(lines)+('\n'+visual if visual else '')
    return result
