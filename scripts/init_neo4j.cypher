CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (d:Document) REQUIRE d.doc_id IS UNIQUE;
CREATE CONSTRAINT tu_id_unique IF NOT EXISTS FOR (t:TextUnit) REQUIRE t.tu_id IS UNIQUE;
CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE;
CREATE CONSTRAINT claim_id_unique IF NOT EXISTS FOR (c:Claim) REQUIRE c.claim_id IS UNIQUE;
CREATE FULLTEXT INDEX textunit_fulltext IF NOT EXISTS FOR (t:TextUnit) ON EACH [t.text];
