from maintai.assistant import retrieve
import sys
checks={'HDF':'problème de refroidissement','PWF':'puissance en watts','RNF':'panne aléatoire',
        'OSF':'surcharge mécanique','TWF':'usure de l outil','RUL':'durée restante','SCORE':'score de panne'}
answers=[(k,retrieve(q,'--ai' in sys.argv)) for k,q in checks.items()]
for k in (1,2):
    print('hit@',k,sum(id in ids[:k] for id,ids in answers)/len(answers))
print(answers)
