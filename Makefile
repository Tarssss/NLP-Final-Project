.PHONY: demo test lint

demo:
	python main.py demo

test:
	python -m unittest discover -s tests -v

lint:
	python -m compileall evoagentx

