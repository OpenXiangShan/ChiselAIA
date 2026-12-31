# Asciidoctor extension for the ChiselAIA micro-architecture specification.
#
# 1. Figures and tables are numbered per chapter ("Figure 4-2", "Table 6-3"), and cross-references
#    to them use that number.
# 2. Page numbering of the body starts at the page given by the attribute body-start-page (relative
#    to the first page after the Contents; written by tools/build.py). Pages before it (Contents,
#    Figures, Tables) get lower-case roman numbers.
# 3. Footnotes are printed at the bottom of the page that holds their reference (see "footnotes at
#    the page bottom" below; tools/build.py plans the space between passes).
require 'asciidoctor/extensions'
require 'json'

class UarchChapterNumbering < Asciidoctor::Extensions::Treeprocessor
  PREFIX = { image: 'Figure', table: 'Table' }

  def process doc
    list = []
    doc.sections.each do |chapter|
      next unless chapter.numbered
      chap = chapter.sectnum.chomp('.')
      counters = Hash.new(0)
      chapter.find_by(traverse_documents: false) {|b| (b.context == :image || b.context == :table) && b.title? }.each do |b|
        n = (counters[b.context] += 1)
        num = %(#{chap}-#{n})
        b.numeral = num
        b.caption = %(#{PREFIX[b.context]} #{num}: )
        b.set_attr 'reftext', %(#{PREFIX[b.context]} #{num})
        list << { 'id' => b.id, 'kind' => PREFIX[b.context], 'num' => num, 'title' => b.title }
      end
    end
    if (out = doc.attr 'captions-file')
      ::File.write out, (::JSON.pretty_generate list)
    end
    doc
  end
end

Asciidoctor::Extensions.register do
  treeprocessor UarchChapterNumbering
end

begin
  require 'asciidoctor/pdf'
  class UarchPdfConverter < (Asciidoctor::Converter.for 'pdf')
    register_for 'pdf'

    def init_pdf doc
      pdf = super
      if (n = doc.attr 'body-start-page') && n.to_i > 0
        @theme.page_numbering_start_at = n.to_i
      end
      uarch_init_footnotes doc
      pdf
    end

    # ------------------------------------------------------------ footnotes at the page bottom
    # A footnote is printed at the bottom of the page that holds its reference, under a short
    # rule, numbered per chapter as before ("[3]"). The space is reserved on each page from a plan
    # that tools/build.py writes between passes:
    #   uarch-footnote-plan    = JSON {"pages":   {"<page>": [index, ...]},
    #                                  "hold":    {"<page>": [index, ...]},
    #                                  "heights": {"<index>": points}}
    #   uarch-footnote-heights = JSON {"<index>": points}, written by each pass
    # (<page> is the physical page number, <index> the footnote's number in the whole document).
    # "hold": a footnote whose reference swaps between page p and p+1 from pass to pass. Its space
    # is reserved on both pages, so that the reference stays on p+1, where its text is printed.
    FN_RULE_GAP = 6        # body to separator rule (pt)
    FN_RULE_WIDTH = 144    # length of the separator rule (2 in)
    FN_TOP_PAD = 5         # separator rule to first footnote
    FN_DEFAULT_HEIGHT = 24 # a footnote not measured yet

    def uarch_init_footnotes doc
      plan_file = doc.attr 'uarch-footnote-plan'
      plan = (plan_file && ::File.exist?(plan_file)) ? (::JSON.parse ::File.read plan_file) : {}
      @uarch_fn_pages = (plan['pages'] || {}).to_h {|k, v| [k.to_i, v] }
      @uarch_fn_hold = (plan['hold'] || {}).to_h {|k, v| [k.to_i, v] }
      @uarch_fn_heights = (plan['heights'] || {}).to_h {|k, v| [k.to_i, v] }
      @uarch_fn_label = {}      # footnote index -> number printed (per chapter)
      @uarch_ref_page = {}      # footnote index -> page its reference was placed on
      @uarch_page_bottom = {}   # page -> bottom margin without the footnote space
    end

    # reference: as Asciidoctor PDF prints it ("[3]", linked to the footnote); the number printed
    # is remembered for the footnote itself
    def convert_inline_footnote node
      if (index = node.attr 'index') && (fn = node.document.footnotes.find {|c| c.index == index })
        anchor = node.type == :xref ? '' : %(<a id="_footnoteref_#{index}">#{DummyText}</a>)
        label = (@uarch_fn_label ||= {})[index] ||
          (defined?(@rendered_footnotes) && @rendered_footnotes ? (@uarch_fn_label[index] = index - @rendered_footnotes.length) : index)
        %(<sup class="wj">#{anchor}[<a anchor="_footnotedef_#{index}">#{label}</a>]</sup>)
      else
        super
      end
    end

    # end of a chapter / of the document: nothing is printed there (the footnotes are drawn at the
    # page bottoms); the chapter's footnotes count as printed, so the next chapter starts at [1]
    def ink_footnotes node
      @rendered_footnotes = node.document.footnotes.dup
      nil
    end

    # the page each reference is placed on
    def add_dest name, reference
      if !scratch? && @uarch_ref_page && (m = /\A_footnoteref_(\d+)\z/.match name.to_s)
        @uarch_ref_page[m[1].to_i] ||= page_number
      end
      super
    end

    # every new page: the bottom margin grows by the space of the footnotes planned for it
    def start_new_page options = {}
      return super if scratch? || @uarch_fn_pages.nil? || !@page_margin || !state.page
      next_num = page_number + 1
      layout = options[:layout] || page.layout
      unless options[:margin]
        # (otherwise the new page keeps the margins of the page before it, footnote space included)
        side = page_side next_num, @folio_placement[:inverted]
        options = options.merge margin: @page_margin[layout][side] if @page_margin[layout] && @page_margin[layout][side]
      end
      return super unless (margin = options[:margin])
      base = ::Array === margin ? (margin.size == 4 ? margin[2] : margin[0]) : margin.to_f
      @uarch_page_bottom[next_num] = base
      options.merge! bottom_margin: base + (uarch_fn_reserve next_num, layout)
      super options
    end

    # heights: [in a portrait page, in a landscape page] (a single number: both)
    def uarch_fn_reserve pgnum, layout
      ids = (@uarch_fn_pages[pgnum] || []) + (@uarch_fn_hold[pgnum] || [])
      return 0 if ids.empty?
      spacing = @theme.footnotes_item_spacing || 0
      (ids.sum {|i| (h = @uarch_fn_heights[i] || FN_DEFAULT_HEIGHT; ::Array === h ? h[layout == :landscape ? 1 : 0] : h) + spacing }) + FN_RULE_GAP + FN_TOP_PAD
    end

    def ink_running_content periphery, doc, skip = [1, 1], body_start_page_number = 1
      super
      return if periphery != :footer || scratch? || @uarch_fn_pages.nil? || @uarch_fn_drawn
      @uarch_fn_drawn = true
      uarch_draw_footnotes doc
      uarch_write_fn_heights doc
    end

    def uarch_fn_markup fn
      label = @uarch_fn_label[fn.index] || fn.index
      %(<a id="_footnotedef_#{fn.index}">#{DummyText}</a>[<a anchor="_footnoteref_#{fn.index}">#{label}</a>] #{fn.text})
    end

    # A footnote is drawn on the page of its reference when the plan reserved its space there
    # (planned or held); otherwise on its planned page (tools/build.py then runs another pass).
    def uarch_fn_draw_pages doc
      draw = {}
      doc.footnotes.each do |fn|
        i = fn.index
        actual = @uarch_ref_page[i]
        planned = (@uarch_fn_pages.find {|_, ids| ids.include? i } || [])[0]
        ok = actual && (((@uarch_fn_pages[actual] || []).include? i) || ((@uarch_fn_hold[actual] || []).include? i))
        pg = ok ? actual : (planned || actual)
        (draw[pg] ||= []) << i if pg
      end
      draw.transform_values(&:sort)
    end

    def uarch_draw_footnotes doc
      fns = doc.footnotes.to_h {|fn| [fn.index, fn] }
      prev = page_number
      spacing = @theme.footnotes_item_spacing || 0
      (uarch_fn_draw_pages doc).each do |pgnum, ids|
        next if pgnum > page_count
        go_to_page pgnum
        base = @uarch_page_bottom[pgnum] || page.margins[:bottom]
        left = page.margins[:left]
        width = page.dimensions[2] - page.margins[:left] - page.margins[:right]
        top = [page.margins[:bottom], base + uarch_fn_reserve(pgnum, page.layout)].max - FN_RULE_GAP
        float do
          canvas do
            save_graphics_state do
              stroke_color @theme.base_border_color || '000000'
              line_width 0.5
              stroke_horizontal_line left, left + FN_RULE_WIDTH, at: top
            end
            # (down to the paper edge: a footnote not planned yet still prints, over the footer)
            bounding_box [left, top - FN_TOP_PAD], width: width, height: top - FN_TOP_PAD do
              theme_font :footnotes do
                ids.each do |i|
                  next unless (fn = fns[i])
                  ink_prose (uarch_fn_markup fn), align: :left, margin_bottom: spacing, normalize: false, hyphenate: false
                end
              end
            end
          end
        end
      end
      go_to_page prev if prev
    end

    # height of each footnote: [set in the width of a portrait page, of a landscape page]
    def uarch_write_fn_heights doc
      return unless (out = doc.attr 'uarch-footnote-heights')
      size = ::PDF::Core::PageGeometry::SIZES[(@theme.page_size || 'A4').to_s.upcase] || page.dimensions[2..3]
      widths = [[size.min, :portrait], [size.max, :landscape]].map do |w, layout|
        m = (@page_margin[layout] || @page_margin[:portrait])[:recto]
        w - m[1] - m[3]
      end
      heights = {}
      theme_font :footnotes do
        doc.footnotes.each do |fn|
          heights[fn.index] = widths.map do |w|
            h = nil
            # (the height is taken in the width of the enclosing box)
            float { canvas { bounding_box([0, bounds.top], width: w) { h = height_of_typeset_text (uarch_fn_markup fn), inline_format: [normalize: false] } } }
            h.round 2
          end
        end
      end
      ::File.write out, (::JSON.pretty_generate heights)
    end

    # A chapter always starts on a portrait page, also when the previous chapter ends with a
    # landscape figure page (so that its footnotes stay on that page and no blank page is added).
    def start_new_chapter chapter
      if page.layout != :portrait
        margin = @page_margin[:portrait][page_side nil, @folio_placement[:inverted]]
        if at_page_top? && page.empty?
          delete_current_page
        end
        advance_page layout: :portrait, margin: margin
        start_new_page if @ppbook && verso_page? && !(chapter.option? 'nonfacing')
      else
        super
      end
    end
  end
rescue LoadError
end

# Keep Verilog sized literals (4'h0, 2'b00, 6'h13) intact: Asciidoctor turns an apostrophe that
# follows a letter or digit into a typographic quote. Here it does so only after a letter, so an
# apostrophe that follows a digit stays straight.
begin
  idx = Asciidoctor::REPLACEMENTS.index { |(rx, _, _)| rx.source.include?("\\\\?'(?=") }
  if idx
    rx, sub, restore = Asciidoctor::REPLACEMENTS[idx]
    new_rx = Regexp.new(rx.source.sub(Asciidoctor::CG_ALNUM, Asciidoctor::CG_ALPHA))
    reps = Asciidoctor::REPLACEMENTS.dup
    reps[idx] = [new_rx, sub, restore]
    Asciidoctor.send(:remove_const, :REPLACEMENTS)
    Asciidoctor.const_set(:REPLACEMENTS, reps.freeze)
  end
end
