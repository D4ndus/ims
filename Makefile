CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra
LDFLAGS = -lsimlib -lm

TARGET = gas_sim
SRC = src/model.cpp
ARCHIVE = 09_xcapkad00_xkrystm00.zip
DOC = $(firstword $(wildcard studie.pdf dokumentace.pdf))

.PHONY: all run zip clean

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) -o $@ $< $(LDFLAGS)

run: $(TARGET)
	mkdir -p results
	./$(TARGET) --trace results/baseline_trace.csv

zip:
	rm -f $(ARCHIVE)
	@if [ -z "$(DOC)" ]; then \
		echo "UPOZORNENI: Soubor studie.pdf (ani dokumentace.pdf) nebyl nalezen!"; \
		exit 1; \
	fi
	zip -q $(ARCHIVE) src/model.cpp Makefile README.md results/*.csv $(DOC)
	@echo "Archiv $(ARCHIVE) vytvoren."

clean:
	rm -f $(TARGET) $(ARCHIVE)
