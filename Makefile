CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra
LDFLAGS = -lsimlib -lm

TARGET = gas_sim
SRC = src/model.cpp
ARCHIVE = 09_xcapkad00_xkrystm00.zip
DOC = dokumentace.pdf

.PHONY: all run experiments zip clean

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) -o $@ $< $(LDFLAGS)

run: $(TARGET)
	./$(TARGET) --trace results/baseline_trace.csv

experiments: $(TARGET)
	python3 scripts/run_experiments.py

zip:
	rm -f $(ARCHIVE)
	@if [ ! -f $(DOC) ]; then \
		echo "UPOZORNENI: Soubor $(DOC) zatim neexistuje! Pridej ho do teto slozky a spust 'make zip' znovu."; \
	fi
	zip -r $(ARCHIVE) src/model.cpp Makefile README.md scripts/run_experiments.py results/*.csv results/plots/*.png $(wildcard $(DOC))
	@echo "Archiv $(ARCHIVE) byl uspesne vytvoren."

clean:
	rm -f $(TARGET) $(ARCHIVE) results/*.csv results/plots/*.png
