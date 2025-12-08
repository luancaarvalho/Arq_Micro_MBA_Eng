# producer/loader.py
"""
Loader responsável por:
- Ler o CSV da API (via ApiHandler)
- Fazer o parsing de cada linha usando o schema real
- Inserir/atualizar (UPSERT) na tabela customers (Postgres source)

Efeito colateral:
- Cada INSERT/UPDATE é capturado pelo Debezium e enviado ao Kafka.
"""

import hashlib
import psycopg2
from psycopg2.extras import execute_batch

from api_handler import ApiHandler


def parse_line(line: str) -> tuple:
    """
    Parser real da linha da API de banking.

    Colunas na ordem (separadas por vírgula ou tab):
    age,job,marital,education,default,housing,loan,contact,month,day_of_week,
    duration,campaign,pdays,previous,poutcome,emp_var_rate,cons_price_idx,
    cons_conf_idx,euribor3m,nr_employed,y
    """
    # Alguns dumps vêm com tab, outros com vírgula. Suportar os dois.
    parts = line.split("\t") if "\t" in line else line.split(",")

    (
        age,
        job,
        marital,
        education,
        default_status,
        housing,
        loan,
        contact,
        month,
        day_of_week,
        duration,
        campaign,
        pdays,
        previous,
        poutcome,
        emp_var_rate,
        cons_price_idx,
        cons_conf_idx,
        euribor3m,
        nr_employed,
        y,
    ) = [p.strip() for p in parts]

    # external_id determinístico com base na linha inteira
    external_id = hashlib.sha256(line.encode("utf-8")).hexdigest()

    return (
        external_id,
        int(age),
        job,
        marital,
        education,
        default_status,
        housing,
        loan,
        contact,
        month,
        day_of_week,
        int(duration),
        int(campaign),
        int(pdays),
        int(previous),
        poutcome,
        float(emp_var_rate),
        float(cons_price_idx),
        float(cons_conf_idx),
        float(euribor3m),
        float(nr_employed),
        int(y),
    )


def main():
    api = ApiHandler()

    conn = psycopg2.connect(
        host="postgres-source",
        port=5432,
        user="cdc_user",
        password="secret",
        dbname="source_db",
    )
    conn.autocommit = False
    cur = conn.cursor()

    batch = []
    batch_size = 500
    first = True

    print("🔄 Lendo dados reais da API e populando Postgres source (UPSERT)...")

    for line in api.get_lines():
        # pular linha de header
        if first:
            first = False
            continue

        record = parse_line(line)
        batch.append(record)

        if len(batch) >= batch_size:
            execute_batch(
                cur,
                """
                INSERT INTO customers (
                    external_id, age, job, marital, education, default_status,
                    housing, loan, contact, month, day_of_week, duration,
                    campaign, pdays, previous, poutcome, emp_var_rate,
                    cons_price_idx, cons_conf_idx, euribor3m, nr_employed, y
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                ON CONFLICT (external_id)
                DO UPDATE SET
                    age            = EXCLUDED.age,
                    job            = EXCLUDED.job,
                    marital        = EXCLUDED.marital,
                    education      = EXCLUDED.education,
                    default_status = EXCLUDED.default_status,
                    housing        = EXCLUDED.housing,
                    loan           = EXCLUDED.loan,
                    contact        = EXCLUDED.contact,
                    month          = EXCLUDED.month,
                    day_of_week    = EXCLUDED.day_of_week,
                    duration       = EXCLUDED.duration,
                    campaign       = EXCLUDED.campaign,
                    pdays          = EXCLUDED.pdays,
                    previous       = EXCLUDED.previous,
                    poutcome       = EXCLUDED.poutcome,
                    emp_var_rate   = EXCLUDED.emp_var_rate,
                    cons_price_idx = EXCLUDED.cons_price_idx,
                    cons_conf_idx  = EXCLUDED.cons_conf_idx,
                    euribor3m      = EXCLUDED.euribor3m,
                    nr_employed    = EXCLUDED.nr_employed,
                    y              = EXCLUDED.y,
                    updated_at     = NOW();
                """,
                batch,
            )
            conn.commit()
            print(f"✔ Batch inserido/atualizado: {len(batch)} registros")
            batch.clear()

    if batch:
        execute_batch(
            cur,
            """
            INSERT INTO customers (
                external_id, age, job, marital, education, default_status,
                housing, loan, contact, month, day_of_week, duration,
                campaign, pdays, previous, poutcome, emp_var_rate,
                cons_price_idx, cons_conf_idx, euribor3m, nr_employed, y
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            ON CONFLICT (external_id)
            DO UPDATE SET
                age            = EXCLUDED.age,
                job            = EXCLUDED.job,
                marital        = EXCLUDED.marital,
                education      = EXCLUDED.education,
                default_status = EXCLUDED.default_status,
                housing        = EXCLUDED.housing,
                loan           = EXCLUDED.loan,
                contact        = EXCLUDED.contact,
                month          = EXCLUDED.month,
                day_of_week    = EXCLUDED.day_of_week,
                duration       = EXCLUDED.duration,
                campaign       = EXCLUDED.campaign,
                pdays          = EXCLUDED.pdays,
                previous       = EXCLUDED.previous,
                poutcome       = EXCLUDED.poutcome,
                emp_var_rate   = EXCLUDED.emp_var_rate,
                cons_price_idx = EXCLUDED.cons_price_idx,
                cons_conf_idx  = EXCLUDED.cons_conf_idx,
                euribor3m      = EXCLUDED.euribor3m,
                nr_employed    = EXCLUDED.nr_employed,
                y              = EXCLUDED.y,
                updated_at     = NOW();
            """,
            batch,
        )
        conn.commit()
        print(f"✔ Batch final inserido/atualizado: {len(batch)} registros")

    cur.close()
    conn.close()
    print("✅ Loader concluído. Debezium deve ter gerado eventos CDC para esses registros.")


if __name__ == "__main__":
    main()
