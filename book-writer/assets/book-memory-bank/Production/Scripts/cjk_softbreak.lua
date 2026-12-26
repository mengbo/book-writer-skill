-- Drops a soft line break that sits between two CJK characters.
--
-- Chinese manuscripts are often hard-wrapped. Pandoc turns a soft line break
-- into a space, which then shows up in the middle of a Chinese sentence in
-- DOCX, EPUB and Typst output. A break between two CJK characters carried no
-- space in the source, so dropping it restores the sentence.

local function is_cjk(cp)
  if cp == nil then return false end
  return (cp >= 0x3000 and cp <= 0x303F)      -- CJK symbols and punctuation
      or (cp >= 0x3400 and cp <= 0x4DBF)      -- Extension A
      or (cp >= 0x4E00 and cp <= 0x9FFF)      -- Unified ideographs
      or (cp >= 0xF900 and cp <= 0xFAFF)      -- compatibility ideographs
      or (cp >= 0xFF00 and cp <= 0xFFEF)      -- full-width forms
      or (cp >= 0x20000 and cp <= 0x2EBEF)    -- extensions B-F
      or (cp >= 0x30000 and cp <= 0x3134F)
      or cp == 0x2014 or cp == 0x2018 or cp == 0x2019 or cp == 0x201C or cp == 0x201D
      or cp == 0x2026 or cp == 0x2013 or cp == 0x00B7
end

local function first_cp(text)
  if not text or text == "" then return nil end
  return utf8.codepoint(text, 1)
end

local function last_cp(text)
  if not text or text == "" then return nil end
  return utf8.codepoint(text, utf8.offset(text, -1))
end

local function edge(el, side)
  if not el then return nil end
  if el.t == "Str" then
    if side == "last" then return last_cp(el.text) else return first_cp(el.text) end
  end
  if el.content ~= nil then
    local content = el.content
    if side == "last" then
      for i = #content, 1, -1 do
        local cp = edge(content[i], "last")
        if cp then return cp end
      end
    else
      for i = 1, #content do
        local cp = edge(content[i], "first")
        if cp then return cp end
      end
    end
  end
  return nil
end

local function fix(inlines)
  local out = {}
  for i, el in ipairs(inlines) do
    if el.t == "SoftBreak" then
      local left, right = edge(out[#out], "last"), edge(inlines[i + 1], "first")
      if not (is_cjk(left) and is_cjk(right)) then
        table.insert(out, el)
      end
    else
      table.insert(out, el)
    end
  end
  return out
end

function Para(el)
  el.content = fix(el.content)
  return el
end

function Plain(el)
  el.content = fix(el.content)
  return el
end
