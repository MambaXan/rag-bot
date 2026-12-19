from rag import ask

while True:
    q = input('\nВопрос (или q для выхода): ')
    if q.strip().lower() == 'q':
        break
    result = ask(q)
    print('\nОтвет:', result['answer'])