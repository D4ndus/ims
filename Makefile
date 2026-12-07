CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra
LDFLAGS = -lsimlib -lm

TARGET = gas_sim
SRC = src/model.cpp
ARCHIVE = 09_xcapkad00_xkrystm00.zip
DOC = $(firstword $(wildcard studie.pdf dokumentace.pdf))

.PHONY: all run experiments plots diagrams zip clean clean-results

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) -o $@ $< $(LDFLAGS)

run: $(TARGET)
	mkdir -p results
	./$(TARGET) --trace results/baseline_trace.csv

experiments: $(TARGET)
	python3 scripts/run_experiments.py

plots:
	python3 scripts/run_experiments.py --plots-only

diagrams:
	python3 scripts/generate_diagrams.py

zip:
	rm -f $(ARCHIVE)
	@if [ -z "$(DOC)" ]; then \
		echo "UPOZORNENI: Soubor studie.pdf (ani dokumentace.pdf) nebyl nalezen!"; \
	fi
	zip -r $(ARCHIVE) src/model.cpp Makefile README.md scripts/run_experiments.py \
		$(wildcard scripts/generate_diagrams.py) \
		results/*.csv $(wildcard results/summary_tables.txt) \
		$(wildcard results/plots/*.png) $(wildcard results/plots/*.pdf) $(DOC)
	@echo "Archiv $(ARCHIVE) vytvoren."

clean:
	rm -f $(TARGET) $(ARCHIVE)

clean-results:
	rm -f results/*.csv results/summary_tables.txt results/plots/*.png results/plots/*.pdf
