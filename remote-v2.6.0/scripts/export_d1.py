"""Export only the four audited public tables. No FTS shadow or private tables."""
import argparse, hashlib, pathlib, sqlite3, unicodedata, json
EXPECTED='a20c4d2f332e870151930ca267ee0e4ff49436c9c297060dafca444f1db34463'
COUNTS={'documents':762,'pages':7181,'utterances':2957,'glossary_entries':500,'metadata':9}
NORM={'documents':['title','site_host_publisher','document_author'],'pages':['text'],'utterances':['text','canonical_name','affiliation_at_meeting'],'glossary_entries':['reading_or_en','definition_text'],'metadata':[]}
def quote(v):
 if v is None:return 'NULL'
 if isinstance(v,int):return str(v)
 if any(ord(ch)<32 and ch not in '\n\t' for ch in v): return "CAST(X'"+v.encode('utf-8').hex()+"' AS TEXT)"
 return "'"+v.replace("'","''")+"'"
def chunks(s):
 # Worst-case escaping doubles bytes. 8000 Unicode chars <=64KB escaped.
 return [s[i:i+8000] for i in range(0,len(s),8000)] or ['']
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--output',default='d1-import.sql');a=p.parse_args()
 source=pathlib.Path(a.db); 
 if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED: raise ValueError('Unexpected source DB')
 c=sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
 if c.execute("select count(*) from pages p join documents d on d.id=p.doc_id where d.publication_level!='full_text'").fetchone()[0]: raise ValueError('non-full-text page')
 if c.execute("select count(*) from utterances u join documents d on d.id=u.doc_id where d.publication_level!='full_text'").fetchone()[0]: raise ValueError('non-full-text utterance')
 maxsize=0; statements=0
 with open(a.output,'w',encoding='utf-8',newline='\n') as f:
  def emit(s):
   nonlocal maxsize,statements
   b=len(s.encode('utf-8'))
   if b>=95000: raise ValueError('SQL statement too large')
   maxsize=max(maxsize,b);statements+=1;f.write(s+';\n')
  for table in ['metadata','documents','pages','utterances','glossary_entries']:
   sql=c.execute("select sql from sqlite_master where type='table' and name=?",(table,)).fetchone()[0]
   if NORM[table]:
    norm_cols=", ".join(n+"_norm TEXT NOT NULL DEFAULT ''" for n in NORM[table])
    if table=="pages": sql=sql.replace("UNIQUE(doc_id, page_num)", norm_cols+", UNIQUE(doc_id, page_num)")
    else: sql=sql.rstrip()[:-1]+", "+norm_cols+")"
   emit(sql)
   rows=c.execute('SELECT * FROM '+table);cols=[x[0] for x in rows.description];n=0
   for r in rows:
    n+=1; data=dict(r)
    for x in NORM[table]: data[x+'_norm']=unicodedata.normalize('NFKC',data[x] or '')
    key='key' if table=='metadata' else 'id'; tails=[]
    for k,v in data.items():
     if isinstance(v,str) and len(v.encode())>20000:
      pieces=chunks(v);data[k]=pieces[0];tails.extend((k,part) for part in pieces[1:])
    # A page may contain original + normalized text, keep initial combined bytes safe.
    stmt=f"INSERT INTO {table} ("+','.join(data)+') VALUES ('+','.join(quote(v) for v in data.values())+')'
    if len(stmt.encode())>=95000:
     for k in ['text','text_norm']:
      if k in data and data[k]:
       tails.insert(0,(k,data[k]));data[k]=''
     stmt=f"INSERT INTO {table} ("+','.join(data)+') VALUES ('+','.join(quote(v) for v in data.values())+')'
    emit(stmt)
    for k,part in tails:
     for piece in chunks(part):emit(f'UPDATE {table} SET {k}={k}||{quote(piece)} WHERE {key}={quote(r[key])}')
   if n!=COUNTS[table]: raise ValueError((table,n))
  for sql, in c.execute("select sql from sqlite_master where type='index' and name in ('idx_documents_public_id','idx_documents_cat_date','idx_documents_pub_level','idx_pages_doc_page','idx_utterances_doc','idx_utterances_cat_date','idx_utterances_speaker','idx_utterances_verif','idx_glossary_doc','idx_glossary_term_norm','idx_glossary_tier_pub')"):
   emit(sql)
 print(json.dumps({'source_sha256':EXPECTED,'rows':COUNTS,'max_statement_bytes':maxsize,'statements':statements,'file_bytes':pathlib.Path(a.output).stat().st_size},indent=2))
if __name__=='__main__':main()
