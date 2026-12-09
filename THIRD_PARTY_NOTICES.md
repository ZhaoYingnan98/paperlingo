# Third-party notices

PaperLingo bundles or derives from the following third-party components. The
MIT license in `LICENSE` applies to PaperLingo's own code only.

---

## pypdf

`vendor/pypdf/` is an unmodified copy of the [pypdf](https://github.com/py-pdf/pypdf)
wheel, used for PDF parsing.

License: BSD 3-Clause

```
Copyright (c) 2006-2008, Mathieu Fenniak
Some contributions copyright (c) 2007, Ashish Kulkarni <kulkarni.ashish@gmail.com>
Some contributions copyright (c) 2014, Steve Witham <switham_github@mac-guyver.com>
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

* Redistributions of source code must retain the above copyright notice, this
  list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above copyright notice,
  this list of conditions and the following disclaimer in the documentation
  and/or other materials provided with the distribution.
* Neither the name of the copyright holder nor the names of its contributors
  may be used to endorse or promote products derived from this software
  without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

---

## CMU Pronouncing Dictionary

`data/ipa.json.gz` is generated from the
[CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) by converting
ARPAbet to IPA.

```
Copyright (C) 1993-2014 by Carnegie Mellon University.
Use of this dictionary for any research or commercial purpose is completely
unrestricted. If you make use of or redistribute this material we request that
you acknowledge its origin in your descriptions.
```

---

## ECDICT

`data/lemma.json.gz` is generated from `lemma.en.txt` of
[ECDICT](https://github.com/skywind3000/ECDICT) (compiled by Lin Wei).

License: MIT

```
Copyright (c) 2017 Lin Wei

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## Data that is intentionally NOT bundled

`data/dict.json.gz` (Chinese glosses, COCA frequency ranks and exam tags) is
built from [mahavivo/english-wordlists](https://github.com/mahavivo/english-wordlists),
which does not state an explicit redistribution license for its compiled lists.
For that reason it is not committed to this repository.

You can generate it locally for personal study:

```bash
python tools/fetch_sources.py     # downloads the raw lists into _raw/
python tools/build_data.py        # writes data/*.json.gz locally
```

Without it the app still works; word cards simply have no Chinese gloss.

The built-in sentence patterns, connectives, collocation lists and rhetorical
move definitions in `lib/data_academic.py` were written for this project and are
covered by the MIT license.
