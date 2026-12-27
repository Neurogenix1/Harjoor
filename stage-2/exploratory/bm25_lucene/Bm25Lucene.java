import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.apache.lucene.analysis.Analyzer;
import org.apache.lucene.analysis.TokenStream;
import org.apache.lucene.analysis.fa.PersianAnalyzer;
import org.apache.lucene.analysis.tokenattributes.CharTermAttribute;
import org.apache.lucene.document.Document;
import org.apache.lucene.document.Field;
import org.apache.lucene.document.StringField;
import org.apache.lucene.document.TextField;
import org.apache.lucene.index.DirectoryReader;
import org.apache.lucene.index.IndexWriter;
import org.apache.lucene.index.IndexWriterConfig;
import org.apache.lucene.search.IndexSearcher;
import org.apache.lucene.search.Query;
import org.apache.lucene.search.ScoreDoc;
import org.apache.lucene.search.TopDocs;
import org.apache.lucene.search.similarities.BM25Similarity;
import org.apache.lucene.store.ByteBuffersDirectory;
import org.apache.lucene.store.Directory;
import org.apache.lucene.util.QueryBuilder;

/**
 * Exploratory BM25 reference run using Apache Lucene 9.12.0
 * BM25Similarity defaults (k1=1.2, b=0.75, discountOverlaps=true) and
 * PersianAnalyzer. Inputs are base64-encoded TSV so no JSON parser is needed.
 *
 * Usage: java -cp "classes;lucene-core-9.12.0.jar;lucene-analysis-common-9.12.0.jar" Bm25Lucene docs.tsv queries.tsv rankings.jsonl tokens.tsv stats.json
 */
public final class Bm25Lucene {
    private static final float K1 = 1.2f;
    private static final float B = 0.75f;

    private static String b64(String s) {
        return new String(Base64.getDecoder().decode(s), StandardCharsets.UTF_8);
    }

    private static String jsonEscape(String s) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default:
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
            }
        }
        return sb.toString();
    }

    private static List<String> analyze(Analyzer analyzer, String field, String text) throws IOException {
        List<String> out = new ArrayList<>();
        try (TokenStream ts = analyzer.tokenStream(field, text)) {
            CharTermAttribute term = ts.addAttribute(CharTermAttribute.class);
            ts.reset();
            while (ts.incrementToken()) {
                out.add(term.toString());
            }
            ts.end();
        }
        return out;
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 5) {
            System.err.println("usage: Bm25Lucene <docs.tsv> <queries.tsv> <rankings.jsonl> <tokens.tsv> <stats.json>");
            System.exit(2);
        }
        Path docsPath = Paths.get(args[0]);
        Path queriesPath = Paths.get(args[1]);
        Path rankingsPath = Paths.get(args[2]);
        Path tokensPath = Paths.get(args[3]);
        Path statsPath = Paths.get(args[4]);

        List<String[]> docs = new ArrayList<>();
        try (BufferedReader br = Files.newBufferedReader(docsPath, StandardCharsets.UTF_8)) {
            String line;
            while ((line = br.readLine()) != null) {
                if (line.isEmpty()) continue;
                String[] parts = line.split("\t", -1);
                docs.add(new String[] { b64(parts[0]), b64(parts[1]), b64(parts[2]) });
            }
        }
        List<String[]> queries = new ArrayList<>();
        try (BufferedReader br = Files.newBufferedReader(queriesPath, StandardCharsets.UTF_8)) {
            String line;
            while ((line = br.readLine()) != null) {
                if (line.isEmpty()) continue;
                String[] parts = line.split("\t", -1);
                queries.add(new String[] { b64(parts[0]), b64(parts[1]) });
            }
        }

        Analyzer analyzer = new PersianAnalyzer();
        Directory dir = new ByteBuffersDirectory();
        try (IndexWriter writer = new IndexWriter(dir, new IndexWriterConfig(analyzer))) {
            for (String[] d : docs) {
                String docId = d[0];
                String title = d[1];
                String text = d[2];
                String indexText = (title == null || title.isEmpty()) ? text : title + "\n" + text;
                Document doc = new Document();
                doc.add(new StringField("doc_id", docId, Field.Store.YES));
                doc.add(new TextField("contents", indexText, Field.Store.NO));
                writer.addDocument(doc);
            }
            writer.commit();
        }

        List<String> docIds = new ArrayList<>();
        for (String[] d : docs) docIds.add(d[0]);

        StringBuilder stats = new StringBuilder();
        stats.append("{\n");
        stats.append("  \"lucene_version\": \"9.12.0\",\n");
        stats.append("  \"analyzer\": \"org.apache.lucene.analysis.fa.PersianAnalyzer\",\n");
        stats.append("  \"similarity\": \"org.apache.lucene.search.similarities.BM25Similarity\",\n");
        stats.append("  \"k1\": ").append(K1).append(",\n");
        stats.append("  \"b\": ").append(B).append(",\n");
        stats.append("  \"discount_overlaps\": true,\n");
        stats.append("  \"index_field\": \"contents\",\n");
        stats.append("  \"index_text\": \"title + \\\"\\\\n\\\" + text when title non-empty, else text\",\n");
        stats.append("  \"tie_break\": \"score desc, doc_id asc\",\n");
        stats.append("  \"num_docs\": ").append(docs.size()).append(",\n");
        stats.append("  \"num_queries\": ").append(queries.size()).append(",\n");
        stats.append("  \"per_query\": [\n");

        try (DirectoryReader reader = DirectoryReader.open(dir);
             BufferedWriter rw = Files.newBufferedWriter(rankingsPath, StandardCharsets.UTF_8);
             BufferedWriter tw = Files.newBufferedWriter(tokensPath, StandardCharsets.UTF_8)) {
            IndexSearcher searcher = new IndexSearcher(reader);
            searcher.setSimilarity(new BM25Similarity(K1, B));
            QueryBuilder qb = new QueryBuilder(analyzer);

            for (int qi = 0; qi < queries.size(); qi++) {
                String queryId = queries.get(qi)[0];
                String queryText = queries.get(qi)[1];

                List<String> tokens = analyze(analyzer, "contents", queryText);
                tw.write(queryId + "\t" + String.join(" ", tokens) + "\n");

                Query query = qb.createBooleanQuery("contents", queryText);
                TopDocs topDocs = searcher.search(query, Math.max(1, docs.size()));

                Map<String, Float> scoreByDoc = new HashMap<>();
                for (String id : docIds) scoreByDoc.put(id, 0.0f);
                for (ScoreDoc sd : topDocs.scoreDocs) {
                    Document hit = searcher.storedFields().document(sd.doc);
                    scoreByDoc.put(hit.get("doc_id"), sd.score);
                }

                List<String> ranked = new ArrayList<>(docIds);
                ranked.sort(new Comparator<String>() {
                    @Override
                    public int compare(String a, String b) {
                        int c = Float.compare(scoreByDoc.get(b), scoreByDoc.get(a));
                        if (c != 0) return c;
                        return a.compareTo(b);
                    }
                });

                for (int i = 0; i < ranked.size(); i++) {
                    String docId = ranked.get(i);
                    float score = scoreByDoc.get(docId);
                    rw.write("{\"query_id\":\"" + jsonEscape(queryId) + "\",\"doc_id\":\"" + jsonEscape(docId)
                            + "\",\"score\":" + Float.toString(score) + ",\"rank\":" + (i + 1) + "}\n");
                }

                float topScore = topDocs.scoreDocs.length > 0 ? topDocs.scoreDocs[0].score : 0.0f;
                stats.append("    {\"query_id\": \"").append(jsonEscape(queryId))
                     .append("\", \"analyzed_token_count\": ").append(tokens.size())
                     .append(", \"matching_docs\": ").append(topDocs.scoreDocs.length)
                     .append(", \"top_score\": ").append(Float.toString(topScore)).append("}");
                if (qi + 1 < queries.size()) stats.append(",");
                stats.append("\n");
            }
        }

        stats.append("  ]\n}\n");
        Files.write(statsPath, stats.toString().getBytes(StandardCharsets.UTF_8));
        analyzer.close();
        dir.close();
        System.out.println("BM25 Lucene run complete: " + docs.size() + " docs, " + queries.size() + " queries");
    }
}
