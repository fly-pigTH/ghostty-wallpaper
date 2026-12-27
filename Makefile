# The shell hook never invokes a compiler.
.PHONY: all demo test

all: .build/signature .build/picker

# The browser and both binaries share the same coastline. Each SVG subpath
# uses an absolute move followed by x/y pairs (implicit lines), then close.
.build/Land.swift: examples/world.svg Makefile
	mkdir -p .build
	@{ echo 'let landRings = """'; grep -E '^M[0-9 ]+Z$$' $<; echo '"""'; } > $@

ARTWORK = Sources/Artwork.swift Sources/Locator.swift .build/Land.swift

.build/signature: Sources/Signature.swift $(ARTWORK)
	mkdir -p .build
	/usr/bin/xcrun swiftc -O -module-cache-path .build/modules $^ -o $@

.build/picker: Sources/Picker.swift $(ARTWORK)
	mkdir -p .build
	/usr/bin/xcrun swiftc -O -module-cache-path .build/modules $^ -o $@

demo: all
	/usr/bin/xcrun swift -module-cache-path .build/modules examples/render.swift
	@echo 'Try the illustrations · 试用示例插画'
	@echo './ghostbg init "$$PWD/.build/postcards"'

test: demo
	/bin/zsh -n ghostbg
	/bin/zsh -n hook.zsh
	python3 -B -m unittest discover -s tests -v
