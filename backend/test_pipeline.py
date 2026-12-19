import sys

from chunking import extract_text, split_text
from db import save_chunks, search
from embeddings import embed_query, embed_texts

path = sys.argv[1]

text = extract_text(path)
chunks = split_text(text)
print(f'Text: {len(text)} symbols, pieces: {len(chunks)}')

vectors = embed_texts(chunks)
save_chunks(chunks, vectors, source=path)
print('Saved in Supabase')

question = input('Ask a question about the document: ')
for r in search(embed_query(question), k=3):
    print(f"\n[{r['similarity']:.2f}] {r['content'][:300]}")