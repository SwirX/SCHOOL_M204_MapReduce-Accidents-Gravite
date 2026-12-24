.PHONY: test echantillon clean

test:
	./mapreduce/test_local.sh

echantillon:
	python3 mapreduce/echantillonner.py data/brut data/echantillon 100

clean:
	rm -f resultats/*.tsv resultats/*.log
