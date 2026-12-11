SELECT pa.part, pa.assembly_step
FROM parts_assembly pa
WHERE finish_date IS NULL;