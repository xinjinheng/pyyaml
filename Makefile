all: build

build:
	python -m pip install -e .

test:
	python -m pytest tests/ -v

clean:
	rm -rf build/ dist/ PyYAML.egg-info/ __pycache__/ lib/yaml/__pycache__/

install:
	python -m pip install -e .
